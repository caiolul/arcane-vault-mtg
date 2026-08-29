import asyncio
import os
import tempfile
from datetime import datetime, timezone

import httpx
import ijson
from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.dialects.sqlite import insert
from sqlalchemy.orm import Session
from .database import SessionLocal
from .models import CardCache

SCRYFALL = "https://api.scryfall.com/cards/named"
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


def card_values(data: dict) -> dict:
    faces = data.get("card_faces") or []
    images = data.get("image_uris") or (
        (faces[0].get("image_uris") or {}) if faces else {}
    )
    return {
        "name": data.get("name", "").casefold(),
        "scryfall_id": data.get("id"),
        "oracle_id": data.get("oracle_id"),
        "image_url": images.get("normal"),
        "image_small": images.get("small"),
        "mana_cost": data.get("mana_cost")
        or " // ".join(face.get("mana_cost", "") for face in faces),
        "mana_value": data.get("cmc"),
        "type_line": data.get("type_line"),
        "oracle_text": data.get("oracle_text")
        or "\n//\n".join(face.get("oracle_text", "") for face in faces),
        "colors": data.get("colors", []),
        "color_identity": data.get("color_identity", []),
        "keywords": data.get("keywords", []),
        "legalities": data.get("legalities", {}),
        "set_code": data.get("set"),
        "rarity": data.get("rarity"),
        "collector_number": data.get("collector_number"),
        "found": True,
    }


def view(card: CardCache):
    return {
        "name": card.name,
        "image_url": card.image_url,
        "mana_cost": card.mana_cost,
        "type_line": card.type_line,
        "oracle_text": card.oracle_text,
        "colors": card.colors,
        "color_identity": card.color_identity,
        "keywords": card.keywords,
        "legalities": card.legalities,
        "found": card.found,
    }


async def enrich(name: str, db: Session, client: httpx.AsyncClient):
    normalized = name.casefold()
    cached = db.get(CardCache, normalized)
    if cached:
        return view(cached)
    await asyncio.sleep(0.075)
    try:
        response = await client.get(SCRYFALL, params={"exact": name})
    except httpx.TimeoutException as exc:
        raise HTTPException(
            504, "O Scryfall demorou para responder. Tente novamente."
        ) from exc
    except httpx.HTTPError as exc:
        raise HTTPException(502, "Não foi possível consultar o Scryfall.") from exc
    if response.status_code == 404:
        card = CardCache(
            name=normalized,
            found=False,
            colors=[],
            color_identity=[],
            keywords=[],
            legalities={},
        )
        db.add(card)
        try:
            db.commit()
        except Exception:
            db.rollback()
            raise
        return view(card)
    if response.status_code == 429:
        raise HTTPException(
            503, "O Scryfall limitou as consultas. Aguarde e tente novamente."
        )
    if response.status_code >= 500:
        raise HTTPException(502, "O Scryfall está temporariamente indisponível.")
    if response.status_code != 200:
        raise HTTPException(502, "Resposta inesperada do Scryfall.")
    data = response.json()
    faces = data.get("card_faces") or []
    image = (data.get("image_uris") or {}).get("normal") or (
        (faces[0].get("image_uris") or {}).get("normal") if faces else None
    )
    oracle = data.get("oracle_text") or "\n//\n".join(
        face.get("oracle_text", "") for face in faces
    )
    mana = data.get("mana_cost") or " // ".join(
        face.get("mana_cost", "") for face in faces
    )
    small_image = (data.get("image_uris") or {}).get("small") or (
        (faces[0].get("image_uris") or {}).get("small") if faces else None
    )
    card = CardCache(
        name=normalized,
        scryfall_id=data.get("id"),
        oracle_id=data.get("oracle_id"),
        image_url=image,
        image_small=small_image,
        mana_cost=mana,
        mana_value=data.get("cmc"),
        type_line=data.get("type_line"),
        oracle_text=oracle,
        colors=data.get("colors", []),
        color_identity=data.get("color_identity", []),
        keywords=data.get("keywords", []),
        legalities=data.get("legalities", {}),
        set_code=data.get("set"),
        rarity=data.get("rarity"),
        collector_number=data.get("collector_number"),
        found=True,
    )
    db.add(card)
    try:
        db.commit()
    except Exception:
        db.rollback()
        raise
    return view(card)


def catalog_status(db: Session) -> dict:
    return {
        **SYNC,
        "cards": db.scalar(select(func.count()).select_from(CardCache)) or 0,
    }


async def sync_catalog(client: httpx.AsyncClient) -> None:
    if SYNC["state"] == "running":
        return
    SYNC.update(state="running", processed=0, message="Baixando catálogo do Scryfall")
    temp_path = None
    try:
        metadata = await client.get(
            "https://api.scryfall.com/bulk-data/oracle-cards", timeout=60
        )
        metadata.raise_for_status()
        descriptor, temp_path = tempfile.mkstemp(suffix=".json")
        os.close(descriptor)
        async with client.stream(
            "GET", metadata.json()["download_uri"], timeout=600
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
                    if len(batch) >= 500:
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


def _save_batch(db: Session, batch: list[dict]) -> None:
    try:
        for values in batch:
            db.execute(
                insert(CardCache)
                .values(**values)
                .on_conflict_do_update(index_elements=["name"], set_=values)
            )
        db.commit()
    except Exception:
        db.rollback()
        raise
