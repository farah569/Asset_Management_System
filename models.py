from datetime import datetime, timezone
from sqlalchemy import (
    Column, String, DateTime, JSON, ForeignKey, Table
)
from sqlalchemy.orm import relationship, DeclarativeBase


class Base(DeclarativeBase):
    pass


# Self-referential many-to-many: an asset can "cover" many other assets
asset_covers = Table(
    "asset_covers",
    Base.metadata,
    Column("parent_id", String, ForeignKey("assets.id", ondelete="CASCADE"), primary_key=True),
    Column("child_id",  String, ForeignKey("assets.id", ondelete="CASCADE"), primary_key=True),
)


class Asset(Base):

    __tablename__ = "assets"

    id         = Column(String, primary_key=True, index=True)
    type       = Column(String, nullable=False)
    value      = Column(String, nullable=False)
    status     = Column(String, nullable=False, default="active")
    source     = Column(String, nullable=False)
    tags       = Column(JSON, nullable=False, default=list)
    metadata_  = Column("metadata", JSON, nullable=False, default=dict)

    first_seen = Column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
    last_seen  = Column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    # Self-referential many-to-many (parent ↔ child / covers)
    covers = relationship(
        "Asset",
        secondary=asset_covers,
        primaryjoin=id == asset_covers.c.parent_id,
        secondaryjoin=id == asset_covers.c.child_id,
        backref="parents",
        lazy="selectin",
    )

    def __repr__(self) -> str:
        return f"<Asset id={self.id!r} type={self.type!r} value={self.value!r}>"