import asyncio, os, tempfile
from datetime import datetime, timezone
import httpx, ijson
from sqlalchemy import func, select
from sqlalchemy.dialects.sqlite import insert
from sqlalchemy.orm import Session
from .database import SessionLocal
from .models import CardCache

API = "https://api.scryfall.com"
HEADERS = {
    "User-Agent": "ArcaneVault/0.3 local collection manager",
    "Accept": "application/json",
}
SYNC = {
    "state": "idle",
    "processed": 0,
    "message": "Catálogo ainda não sincronizado",
    "updated_at": None,
}


def _image(data: dict, size: str):
    faces = data.get("card_faces") or []
    return (data.get("image_uris") or {}).get(size) or (
        (faces[0].get("image_uris") or {}).get(size) if faces else None
    )


def card_values(data: dict) -> dict:
    faces = data.get("card_faces") or []
    return {
        "name": data.get("name", "").casefold(),
        "scryfall_id": data.get("id"),
        "oracle_id": data.get("oracle_id"),
        "image_url": _image(data, "normal"),
        "image_small": _image(data, "small"),
        "mana_cost": data.get("mana_cost")
        or " // ".join(f.get("mana_cost", "") for f in faces),
        "mana_value": data.get("cmc"),
        "type_line": data.get("type_line"),
        "oracle_text": data.get("oracle_text")
        or "\n//\n".join(f.get("oracle_text", "") for f in faces),
        "colors": data.get("colors", []),
        "color_identity": data.get("color_identity", []),
        "keywords": data.get("keywords", []),
        "legalities": data.get("legalities", {}),
        "set_code": data.get("set"),
        "rarity": data.get("rarity"),
        "collector_number": data.get("collector_number"),
        "found": True,
    }


def view(card: CardCache) -> dict:
    fields = (
        "name",
        "scryfall_id",
        "image_url",
        "image_small",
        "mana_cost",
        "mana_value",
        "type_line",
        "oracle_text",
        "colors",
        "color_identity",
        "keywords",
        "legalities",
        "set_code",
        "rarity",
        "found",
    )
    return {field: getattr(card, field) for field in fields}


async def enrich(name: str, db: Session):
    cached = db.get(CardCache, name.casefold())
    if cached and cached.found:
        return view(cached)
    await asyncio.sleep(0.075)
    async with httpx.AsyncClient(timeout=20, headers=HEADERS) as client:
        response = await client.get(f"{API}/cards/named", params={"exact": name})
    values = (
        card_values(response.json())
        if response.status_code == 200
        else {
            "name": name.casefold(),
            "found": False,
            "colors": [],
            "color_identity": [],
            "keywords": [],
            "legalities": {},
        }
    )
    db.execute(
        insert(CardCache)
        .values(**values)
        .on_conflict_do_update(index_elements=["name"], set_=values)
    )
    db.commit()
    return view(db.get(CardCache, name.casefold()))


def catalog_status(db: Session) -> dict:
    return {
        **SYNC,
        "cards": db.scalar(select(func.count()).select_from(CardCache)) or 0,
    }


async def sync_catalog() -> None:
    if SYNC["state"] == "running":
        return
    SYNC.update(state="running", processed=0, message="Baixando catálogo do Scryfall")
    temp_path = None
    try:
        async with httpx.AsyncClient(
            timeout=httpx.Timeout(60, read=600), headers=HEADERS, follow_redirects=True
        ) as client:
            meta_response = await client.get(f"{API}/bulk-data/default-cards")
            meta_response.raise_for_status()
            fd, temp_path = tempfile.mkstemp(suffix=".json")
            os.close(fd)
            async with client.stream(
                "GET", meta_response.json()["download_uri"]
            ) as response:
                response.raise_for_status()
                with open(temp_path, "wb") as target:
                    async for chunk in response.aiter_bytes(1024 * 1024):
                        target.write(chunk)
        SYNC["message"] = "Importando cartas no banco local"
        db = SessionLocal()
        try:
            batch = []
            with open(temp_path, "rb") as source:
                for card in ijson.items(source, "item"):
                    if card.get("object") != "card" or not card.get("name"):
                        continue
                    batch.append(card_values(card))
                    if len(batch) == 500:
                        _save_batch(db, batch)
                        SYNC["processed"] += len(batch)
                        batch.clear()
                if batch:
                    _save_batch(db, batch)
                    SYNC["processed"] += len(batch)
        finally:
            db.close()
        SYNC.update(
            state="ready",
            message="Catálogo local atualizado",
            updated_at=datetime.now(timezone.utc).isoformat(),
        )
    except Exception as exc:
        SYNC.update(state="error", message=f"Falha na sincronização: {exc}")
    finally:
        if temp_path and os.path.exists(temp_path):
            os.unlink(temp_path)


def _save_batch(db: Session, batch: list[dict]):
    for values in batch:
        db.execute(
            insert(CardCache)
            .values(**values)
            .on_conflict_do_update(index_elements=["name"], set_=values)
        )
    db.commit()
