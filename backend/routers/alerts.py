from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func, update
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from models import Alert
from schemas import AlertOut

router = APIRouter()


@router.get("/entities/{entity_id}/alerts", response_model=list[AlertOut])
async def get_alerts(
    entity_id: str,
    unread_only: bool = Query(False),
    severity: Optional[str] = Query(None, pattern="^(info|warning|critical)$"),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
):
    query = (
        select(Alert)
        .where(Alert.entity_id == entity_id)
        .order_by(Alert.created_at.desc())
    )

    if unread_only:
        query = query.where(Alert.is_read == False)  # noqa: E712
    if severity:
        query = query.where(Alert.severity == severity)

    query = query.offset(offset).limit(limit)
    result = await db.execute(query)
    return result.scalars().all()


@router.patch("/alerts/{alert_id}/read")
async def mark_read(alert_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Alert).where(Alert.id == alert_id))
    alert = result.scalar_one_or_none()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    alert.is_read = True
    await db.commit()
    return {"status": "ok"}


@router.post("/alerts/read-all")
async def mark_all_read(entity_id: str, db: AsyncSession = Depends(get_db)):
    await db.execute(
        update(Alert)
        .where(Alert.entity_id == entity_id, Alert.is_read == False)  # noqa: E712
        .values(is_read=True)
    )
    await db.commit()
    return {"status": "ok"}
