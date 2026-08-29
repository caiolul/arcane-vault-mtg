import asyncio
import httpx
from sqlalchemy.orm import Session
from .models import CardCache

SCRYFALL = "https://api.scryfall.com/cards/named"
HEADERS = {
    "User-Agent": "ArcaneVault/0.2 local collection manager",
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
        "legalities": card.legalities,
        "found": card.found,
    }


async def enrich(name: str, db: Session):
    cached = db.get(CardCache, name.casefold())
    if cached:
        return view(cached)
    await asyncio.sleep(0.075)
    async with httpx.AsyncClient(timeout=15, headers=HEADERS) as client:
        response = await client.get(SCRYFALL, params={"exact": name})
    if response.status_code == 200:
        data = response.json()
        faces = data.get("card_faces") or []
        image = (data.get("image_uris") or {}).get("normal") or (
            (faces[0].get("image_uris") or {}).get("normal") if faces else None
        )
        oracle = data.get("oracle_text") or "\n//\n".join(
            f.get("oracle_text", "") for f in faces
        )
        mana = data.get("mana_cost") or " // ".join(
            f.get("mana_cost", "") for f in faces
        )
        card = CardCache(
            name=name.casefold(),
            scryfall_id=data.get("id"),
            image_url=image,
            mana_cost=mana,
            type_line=data.get("type_line"),
            oracle_text=oracle,
            colors=data.get("colors", []),
            legalities=data.get("legalities", {}),
            found=True,
        )
    else:
        card = CardCache(name=name.casefold(), found=False, colors=[], legalities={})
    db.add(card)
    db.commit()
    return view(card)
