from typing import Literal

from pydantic import BaseModel, Field

DeckFormat = Literal["commander", "sixty"]


class DeckCreate(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    format: DeckFormat


class DeckUpdate(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    format: DeckFormat


class DeckPreferences(BaseModel):
    intent: Literal["fun", "casual", "optimized", "cedh"] = "casual"
    strategy: str | None = Field(default=None, max_length=120)
    win_condition: str | None = Field(default=None, max_length=300)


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
    intent: str = "casual"
    strategy: str | None = None
    win_condition: str | None = None
    cards: list[DeckCardOut]
