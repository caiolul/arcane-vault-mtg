import asyncio
import httpx
from fastapi import HTTPException
from sqlalchemy.orm import Session
from .models import CardCache

SCRYFALL = "https://api.scryfall.com/cards/named"
HEADERS = {
    "User-Agent": "ArcaneVault/0.3 local collection manager",
    "Accept": "application/json",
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
