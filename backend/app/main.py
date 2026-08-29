import csv, io
from collections import OrderedDict
from fastapi import Depends, FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session
from .database import Base, engine, session
from .models import CardCache, Deck, DeckCard, InventoryItem
from .scryfall import enrich

app = FastAPI(title="Arcane Vault API", version="0.2.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup():
    Base.metadata.create_all(engine)


class DeckIn(BaseModel):
    name: str = Field(min_length=1)
    format: str = Field(pattern="^(commander|sixty)$")


class CardIn(BaseModel):
    card_name: str
    quantity: int = Field(ge=1)
    commander: bool = False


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
async def card_details(payload: dict, db: Session = Depends(session)):
    return await enrich(str(payload.get("name", "")).strip(), db)


@app.get("/decks")
def decks(db: Session = Depends(session)):
    return [
        {
            "id": d.id,
            "name": d.name,
            "format": d.format,
            "cards": [
                {
                    "id": c.id,
                    "name": c.card_name,
                    "quantity": c.quantity,
                    "commander": c.commander,
                }
                for c in d.cards
            ],
        }
        for d in db.scalars(select(Deck)).all()
    ]


@app.post("/decks", status_code=201)
def create_deck(data: DeckIn, db: Session = Depends(session)):
    d = Deck(name=data.name, format=data.format)
    db.add(d)
    db.commit()
    db.refresh(d)
    return {"id": d.id, "name": d.name, "format": d.format, "cards": []}


@app.post("/decks/{deck_id}/cards")
def add_card(deck_id: int, data: CardIn, db: Session = Depends(session)):
    deck = db.get(Deck, deck_id)
    if not deck:
        raise HTTPException(404, "Deck não encontrado")
    owned = (
        db.scalar(
            select(func.sum(InventoryItem.quantity)).where(
                InventoryItem.card_name == data.card_name
            )
        )
        or 0
    )
    current = (
        db.scalar(
            select(func.sum(DeckCard.quantity)).where(
                DeckCard.card_name == data.card_name
            )
        )
        or 0
    )
    if current + data.quantity > owned:
        raise HTTPException(409, "Quantidade indisponível no inventário")
    item = db.scalar(
        select(DeckCard).where(
            DeckCard.deck_id == deck_id, DeckCard.card_name == data.card_name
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


@app.delete("/decks/{deck_id}/cards/{card_name}", status_code=204)
def remove_card(deck_id: int, card_name: str, db: Session = Depends(session)):
    item = db.scalar(
        select(DeckCard).where(
            DeckCard.deck_id == deck_id, DeckCard.card_name == card_name
        )
    )
    if not item:
        raise HTTPException(404, "Carta não encontrada")
    if item.quantity > 1:
        item.quantity -= 1
    else:
        db.delete(item)
    db.commit()
