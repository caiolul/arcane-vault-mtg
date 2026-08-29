from typing import Literal

from pydantic import BaseModel, Field


DeckFormat = Literal["commander", "sixty"]


class DeckCreate(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    format: DeckFormat


class DeckUpdate(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    format: DeckFormat


class DeckCardCreate(BaseModel):
    card_name: str = Field(min_length=1)
    quantity: int = Field(ge=1)
    commander: bool = False


class DeckCardOut(BaseModel):
    id: int
    name: str
    quantity: int
    commander: bool


class DeckOut(BaseModel):
    id: int
    name: str
    format: DeckFormat
    cards: list[DeckCardOut]
