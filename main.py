#FastAPI application — Track B (Minimal API).

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from fastapi import Depends, FastAPI, HTTPException, status
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db, init_db
from models import Asset

# Application

app = FastAPI(
    title="Asset Import API",
    description="Minimal API — Track B",
    version="1.0.0",
)


@app.on_event("startup")
async def startup() -> None:
    """Create tables on first boot (idempotent)."""
    await init_db()

# Pydantic schemas

class AssetIn(BaseModel):
    """Schema for a single incoming asset object."""

    id: str
    type: str
    value: str
    status: str = "active"
    source: str
    tags: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)

    model_config = {"extra": "ignore"}


class AssetResult(BaseModel):
    """Per-asset result returned in the import response."""

    id: str
    action: str          # "created" | "updated"
    last_seen: datetime


class ImportResponse(BaseModel):
    imported: int
    results: list[AssetResult]

# POST /import

@app.post(
    "/import",
    response_model=ImportResponse,
    status_code=status.HTTP_200_OK,
    summary="Import a list of assets (with deduplication)",
)
async def import_assets(
    payload: list[AssetIn] | list[list[AssetIn]],
    db: AsyncSession = Depends(get_db),
) -> ImportResponse:
   
    # Flatten list-of-lists → flat list
    flat: list[AssetIn] = []
    for item in payload:
        if isinstance(item, list):
            flat.extend(item)
        else:
            flat.append(item)  # type: ignore[arg-type]

    if not flat:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Payload must contain at least one asset.",
        )

    now = datetime.now(timezone.utc)
    results: list[AssetResult] = []

    # Fetch all existing assets whose ids appear in the payload (one query)
    incoming_ids = [a.id for a in flat]
    existing_rows = (
        await db.execute(select(Asset).where(Asset.id.in_(incoming_ids)))
    ).scalars().all()
    existing_map: dict[str, Asset] = {row.id: row for row in existing_rows}

    for asset_in in flat:
        action: str

        if asset_in.id in existing_map:
            # UPDATE
            row = existing_map[asset_in.id]
            row.type      = asset_in.type
            row.value     = asset_in.value
            row.status    = asset_in.status
            row.source    = asset_in.source
            row.tags      = asset_in.tags
            row.metadata_ = asset_in.metadata
            row.last_seen = now
            action = "updated"
        else:
            # INSERT
            row = Asset(
                id        = asset_in.id,
                type      = asset_in.type,
                value     = asset_in.value,
                status    = asset_in.status,
                source    = asset_in.source,
                tags      = asset_in.tags,
                metadata_ = asset_in.metadata,
                first_seen= now,
                last_seen = now,
            )
            db.add(row)
            existing_map[asset_in.id] = row  # guard against duplicates within the same batch
            action = "created"

        results.append(AssetResult(id=asset_in.id, action=action, last_seen=now))

    # db.commit() is called automatically by the get_db dependency
    return ImportResponse(imported=len(results), results=results)

# AI analysis endpoints

from ai_services import assess_risk, categorize_asset  # noqa: E402

class RiskResponse(BaseModel):
    asset_id: str
    asset_type: str
    value: str
    risk_summary: str


class CategoryResponse(BaseModel):
    asset_id: str
    value: str
    category: str   


async def _get_asset_or_404(asset_id: str, db: AsyncSession) -> Asset:
    """Shared helper: fetch an Asset by PK or raise 404."""
    row: Asset | None = (
        await db.execute(select(Asset).where(Asset.id == asset_id))
    ).scalar_one_or_none()
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Asset '{asset_id}' not found.",
        )
    return row


@app.get(
    "/analyze/risk/{asset_id}",
    response_model=RiskResponse,
    summary="LLM-generated 2-sentence risk summary for an asset",
)
async def analyze_risk(
    asset_id: str,
    db: AsyncSession = Depends(get_db),
) -> RiskResponse:
    
    asset = await _get_asset_or_404(asset_id, db)

    summary = await assess_risk(
        asset_type=asset.type,
        value=asset.value,
        metadata=asset.metadata_,
    )

    return RiskResponse(
        asset_id=asset.id,
        asset_type=asset.type,
        value=asset.value,
        risk_summary=summary,
    )


@app.get(
    "/analyze/categorize/{asset_id}",
    response_model=CategoryResponse,
    summary="LLM-based environment categorization (prod / staging / dev)",
)
async def analyze_categorize(
    asset_id: str,
    db: AsyncSession = Depends(get_db),
) -> CategoryResponse:
    
    asset = await _get_asset_or_404(asset_id, db)

    category = await categorize_asset(asset.value)

    return CategoryResponse(
        asset_id=asset.id,
        value=asset.value,
        category=category,
    )