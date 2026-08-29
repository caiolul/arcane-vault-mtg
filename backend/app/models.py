from sqlalchemy import (
    Boolean,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .database import Base


class CardCache(Base):
    __tablename__ = "card_cache"
    name: Mapped[str] = mapped_column(String, primary_key=True)
    scryfall_id: Mapped[str | None] = mapped_column(String)
    oracle_id: Mapped[str | None] = mapped_column(String, index=True)
    image_url: Mapped[str | None] = mapped_column(String)
    image_small: Mapped[str | None] = mapped_column(String)
    mana_cost: Mapped[str | None] = mapped_column(String)
    mana_value: Mapped[float | None] = mapped_column(Float)
    type_line: Mapped[str | None] = mapped_column(String)
    oracle_text: Mapped[str | None] = mapped_column(Text)
    colors: Mapped[list] = mapped_column(JSON, default=list)
    color_identity: Mapped[list] = mapped_column(JSON, default=list)
    keywords: Mapped[list] = mapped_column(JSON, default=list)
    legalities: Mapped[dict] = mapped_column(JSON, default=dict)
    set_code: Mapped[str | None] = mapped_column(String)
    rarity: Mapped[str | None] = mapped_column(String)
    collector_number: Mapped[str | None] = mapped_column(String)
    found: Mapped[bool] = mapped_column(Boolean, default=True)


class InventoryItem(Base):
    __tablename__ = "inventory_items"
    __table_args__ = (UniqueConstraint("folder", "card_name"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    folder: Mapped[str] = mapped_column(String, index=True)
    card_name: Mapped[str] = mapped_column(String, index=True)
    quantity: Mapped[int] = mapped_column(Integer)


class Deck(Base):
    __tablename__ = "decks"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String)
    format: Mapped[str] = mapped_column(String)
    intent: Mapped[str] = mapped_column(String, default="casual")
    strategy: Mapped[str | None] = mapped_column(String)
    win_condition: Mapped[str | None] = mapped_column(Text)
    cards: Mapped[list["DeckCard"]] = relationship(
        cascade="all, delete-orphan", back_populates="deck"
    )


class DeckCard(Base):
    __tablename__ = "deck_cards"
    __table_args__ = (UniqueConstraint("deck_id", "card_name"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    deck_id: Mapped[int] = mapped_column(ForeignKey("decks.id", ondelete="CASCADE"))
    card_name: Mapped[str] = mapped_column(String)
    quantity: Mapped[int] = mapped_column(Integer, default=1)
    commander: Mapped[bool] = mapped_column(Boolean, default=False)
    deck: Mapped[Deck] = relationship(back_populates="cards")
