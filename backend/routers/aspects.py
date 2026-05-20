from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from database import get_db
from models import Entity, Aspect
from schemas import AspectCreate, AspectUpdate, AspectOut

router = APIRouter()


@router.post("/{entity_id}/aspects", response_model=AspectOut, status_code=status.HTTP_201_CREATED)
async def create_aspect(entity_id: str, body: AspectCreate, db: AsyncSession = Depends(get_db)):
    # Verify entity exists
    result = await db.execute(select(Entity).where(Entity.id == entity_id))
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Entity not found")

    aspect = Aspect(entity_id=entity_id, **body.model_dump())
    db.add(aspect)
    await db.commit()
    await db.refresh(aspect)
    return aspect


@router.get("/{entity_id}/aspects", response_model=list[AspectOut])
async def list_aspects(entity_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Aspect).where(Aspect.entity_id == entity_id).order_by(Aspect.created_at)
    )
    return result.scalars().all()


@router.patch("/{entity_id}/aspects/{aspect_id}", response_model=AspectOut)
async def update_aspect(entity_id: str, aspect_id: str, body: AspectUpdate,
                        db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Aspect).where(Aspect.id == aspect_id, Aspect.entity_id == entity_id)
    )
    aspect = result.scalar_one_or_none()
    if not aspect:
        raise HTTPException(status_code=404, detail="Aspect not found")

    for field, value in body.model_dump(exclude_unset=True).items():
        setattr(aspect, field, value)
    await db.commit()
    await db.refresh(aspect)
    return aspect


@router.delete("/{entity_id}/aspects/{aspect_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_aspect(entity_id: str, aspect_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Aspect).where(Aspect.id == aspect_id, Aspect.entity_id == entity_id)
    )
    aspect = result.scalar_one_or_none()
    if not aspect:
        raise HTTPException(status_code=404, detail="Aspect not found")
    await db.delete(aspect)
    await db.commit()
