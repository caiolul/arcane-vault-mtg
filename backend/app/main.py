import asyncio
import csv, io
from collections import OrderedDict
from contextlib import asynccontextmanager

import httpx
from fastapi import Depends, FastAPI, File, HTTPException, Request, Response, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session
from .analysis import analyze
from .database import Base, engine, migrate_legacy_schema, session
from .models import CardCache, Deck, DeckCard, InventoryItem
from .schemas import DeckCardCreate, DeckCreate, DeckOut, DeckPreferences, DeckUpdate
from .scryfall import HEADERS, catalog_status, enrich, sync_catalog


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(engine)
    migrate_legacy_schema()
    async with httpx.AsyncClient(timeout=15, headers=HEADERS) as client:
        app.state.http_client = client
        yield


app = FastAPI(title="Arcane Vault API", version="0.4.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/inventory")
def inventory(q: str = "", folder: str | None = None, db: Session = Depends(session)):
    query = select(InventoryItem, CardCache).outerjoin(
        CardCache, func.lower(InventoryItem.card_name) == CardCache.name
    )
    if q:
        query = query.where(InventoryItem.card_name.ilike(f"%{q}%"))
    if folder:
        query = query.where(InventoryItem.folder == folder)
    rows = db.execute(query.order_by(InventoryItem.card_name)).all()
    return [
        {
            "id": i.id,
            "folder": i.folder,
            "name": i.card_name,
            "quantity": i.quantity,
            "details": (
                {
                    "image_url": c.image_url,
                    "mana_cost": c.mana_cost,
                    "type_line": c.type_line,
                    "oracle_text": c.oracle_text,
                    "colors": c.colors,
                    "color_identity": c.color_identity,
                    "mana_value": c.mana_value,
                    "keywords": c.keywords,
                }
                if c
                else None
            ),
        }
        for i, c in rows
    ]


@app.get("/folders")
def folders(db: Session = Depends(session)):
    return [
        {"name": n, "count": c}
        for n, c in db.execute(
            select(InventoryItem.folder, func.count()).group_by(InventoryItem.folder)
        ).all()
    ]


def parse_inventory_csv(raw: str) -> tuple[list[InventoryItem], int, int]:
    rows = list(csv.DictReader(io.StringIO(raw)))
    grouped: OrderedDict[tuple[str, str], dict] = OrderedDict()
    valid_rows = 0
    for line_number, row in enumerate(rows, start=2):
        name = (row.get("card_name") or row.get("name") or "").strip()
        folder = (
            row.get("folder_name") or row.get("folder") or "Sem pasta"
        ).strip() or "Sem pasta"
        quantity_value = row.get("quanttity") or row.get("quantity") or "1"
        try:
            quantity = int(quantity_value)
        except (TypeError, ValueError) as exc:
            raise HTTPException(
                400, f"Quantidade inválida na linha {line_number}: {quantity_value!r}"
            ) from exc
        if not name or quantity <= 0:
            continue
        valid_rows += 1
        key = (folder.casefold(), name.casefold())
        if key in grouped:
            grouped[key]["quantity"] += quantity
        else:
            grouped[key] = {"folder": folder, "card_name": name, "quantity": quantity}
    items = [InventoryItem(**values) for values in grouped.values()]
    return items, valid_rows, valid_rows - len(items)


@app.post("/inventory/import")
async def import_inventory(
    file: UploadFile = File(...), db: Session = Depends(session)
):
    try:
        raw = (await file.read()).decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise HTTPException(400, "O arquivo precisa estar em UTF-8") from exc
    parsed, source_rows, merged_duplicates = parse_inventory_csv(raw)
    if not parsed:
        raise HTTPException(400, "Nenhuma carta válida encontrada")
    try:
        # Exclusão e inserção fazem parte da mesma transação: em caso de falha,
        # o inventário anterior permanece intacto.
        db.execute(delete(InventoryItem))
        db.add_all(parsed)
        db.commit()
    except Exception as exc:
        db.rollback()
        raise HTTPException(500, "Não foi possível salvar o inventário") from exc
    return {
        "imported": len(parsed),
        "source_rows": source_rows,
        "merged_duplicates": merged_duplicates,
    }


@app.post("/cards/enrich")
async def card_details(payload: dict, request: Request, db: Session = Depends(session)):
    name = str(payload.get("name", "")).strip()
    if not name:
        raise HTTPException(400, "Informe o nome da carta")
    return await enrich(name, db, request.app.state.http_client)


def deck_view(deck: Deck):
    return {
        "id": deck.id,
        "name": deck.name,
        "format": deck.format,
        "intent": deck.intent or "casual",
        "strategy": deck.strategy,
        "win_condition": deck.win_condition,
        "cards": [
            {
                "id": card.id,
                "name": card.card_name,
                "quantity": card.quantity,
                "commander": card.commander,
            }
            for card in deck.cards
        ],
    }


@app.get("/decks", response_model=list[DeckOut])
def decks(db: Session = Depends(session)):
    return [deck_view(deck) for deck in db.scalars(select(Deck)).all()]


@app.post("/decks", status_code=201, response_model=DeckOut)
def create_deck(data: DeckCreate, db: Session = Depends(session)):
    d = Deck(name=data.name.strip(), format=data.format)
    db.add(d)
    db.commit()
    db.refresh(d)
    return deck_view(d)


@app.put("/decks/{deck_id}", response_model=DeckOut)
def update_deck(deck_id: int, data: DeckUpdate, db: Session = Depends(session)):
    deck = db.get(Deck, deck_id)
    if not deck:
        raise HTTPException(404, "Deck não encontrado")
    deck.name, deck.format = data.name.strip(), data.format
    if data.format != "commander":
        for card in deck.cards:
            card.commander = False
    db.commit()
    return deck_view(deck)


@app.patch("/decks/{deck_id}", response_model=DeckOut)
def update_deck_preferences(
    deck_id: int, data: DeckPreferences, db: Session = Depends(session)
):
    deck = db.get(Deck, deck_id)
    if not deck:
        raise HTTPException(404, "Deck não encontrado")
    deck.intent, deck.strategy, deck.win_condition = (
        data.intent,
        data.strategy,
        data.win_condition,
    )
    db.commit()
    return deck_view(deck)


@app.delete("/decks/{deck_id}", status_code=204)
def delete_deck(deck_id: int, db: Session = Depends(session)):
    deck = db.get(Deck, deck_id)
    if not deck:
        raise HTTPException(404, "Deck não encontrado")
    db.delete(deck)
    db.commit()
    return Response(status_code=204)


@app.post("/decks/{deck_id}/cards")
def add_card(deck_id: int, data: DeckCardCreate, db: Session = Depends(session)):
    deck = db.get(Deck, deck_id)
    if not deck:
        raise HTTPException(404, "Deck não encontrado")
    owned = (
        db.scalar(
            select(func.sum(InventoryItem.quantity)).where(
                func.lower(InventoryItem.card_name) == data.card_name.casefold()
            )
        )
        or 0
    )
    current = (
        db.scalar(
            select(func.sum(DeckCard.quantity)).where(
                DeckCard.deck_id == deck_id,
                func.lower(DeckCard.card_name) == data.card_name.casefold(),
            )
        )
        or 0
    )
    if current + data.quantity > owned:
        raise HTTPException(409, "Quantidade indisponível neste deck")
    if data.commander and deck.format != "commander":
        raise HTTPException(409, "Apenas decks Commander possuem comandante")
    if data.commander:
        for current_commander in deck.cards:
            current_commander.commander = False
    item = db.scalar(
        select(DeckCard).where(
            DeckCard.deck_id == deck_id,
            func.lower(DeckCard.card_name) == data.card_name.casefold(),
        )
    )
    if item:
        item.quantity += data.quantity
        item.commander = data.commander or item.commander
    else:
        db.add(
            DeckCard(
                deck_id=deck_id,
                card_name=data.card_name,
                quantity=data.quantity,
                commander=data.commander,
            )
        )
    db.commit()
    return {"ok": True}


@app.put("/decks/{deck_id}/commander/{card_name}")
def set_commander(deck_id: int, card_name: str, db: Session = Depends(session)):
    deck = db.get(Deck, deck_id)
    if not deck:
        raise HTTPException(404, "Deck não encontrado")
    if deck.format != "commander":
        raise HTTPException(409, "Este não é um deck Commander")
    target = db.scalar(
        select(DeckCard).where(
            DeckCard.deck_id == deck_id,
            func.lower(DeckCard.card_name) == card_name.casefold(),
        )
    )
    if not target:
        raise HTTPException(404, "Carta não encontrada no deck")
    for card in deck.cards:
        card.commander = card.id == target.id
    db.commit()
    return {"ok": True}


@app.delete("/decks/{deck_id}/cards/{card_name}", status_code=204)
def remove_card(deck_id: int, card_name: str, db: Session = Depends(session)):
    item = db.scalar(
        select(DeckCard).where(
            DeckCard.deck_id == deck_id,
            func.lower(DeckCard.card_name) == card_name.casefold(),
        )
    )
    if not item:
        raise HTTPException(404, "Carta não encontrada")
    if item.quantity > 1:
        item.quantity -= 1
    else:
        db.delete(item)
    db.commit()
    return Response(status_code=204)


@app.get("/catalog/status")
def get_catalog_status(db: Session = Depends(session)):
    return catalog_status(db)


@app.post("/catalog/sync", status_code=202)
async def start_catalog_sync(request: Request, db: Session = Depends(session)):
    status = catalog_status(db)
    if status["state"] != "running":
        asyncio.create_task(sync_catalog(request.app.state.http_client))
    return {"started": status["state"] != "running"}


@app.get("/decks/{deck_id}/analysis")
def deck_analysis(deck_id: int, db: Session = Depends(session)):
    deck = db.get(Deck, deck_id)
    if not deck:
        raise HTTPException(404, "Deck não encontrado")
    cards = []
    for item in deck.cards:
        cached = db.get(CardCache, item.card_name.casefold())
        cards.append(
            {
                "name": item.card_name,
                "quantity": item.quantity,
                "commander": item.commander,
                "oracle_text": cached.oracle_text if cached else None,
                "type_line": cached.type_line if cached else None,
                "color_identity": cached.color_identity if cached else [],
                "found": bool(cached and cached.found),
            }
        )
    result = analyze(cards, deck.intent or "casual")
    result["declared"] = {
        "intent": deck.intent or "casual",
        "strategy": deck.strategy,
        "win_condition": deck.win_condition,
    }
    return result
