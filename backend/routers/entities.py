from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from database import get_db
from models import Entity
from schemas import EntityCreate, EntityOut

router = APIRouter()


@router.post("", response_model=EntityOut, status_code=status.HTTP_201_CREATED)
async def create_entity(body: EntityCreate, db: AsyncSession = Depends(get_db)):
    # Check duplicate
    result = await db.execute(select(Entity).where(Entity.name == body.name))
    if result.scalar_one_or_none():
        raise HTTPException(status_code=409, detail="Entity already exists")

    normalized = body.name.strip().lower()
    entity = Entity(name=body.name.strip(), normalized=normalized, aliases=body.aliases)
    db.add(entity)
    await db.commit()
    await db.refresh(entity)
    return entity


@router.get("", response_model=list[EntityOut])
async def list_entities(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Entity).order_by(Entity.created_at.desc()))
    return result.scalars().all()


@router.get("/{entity_id}", response_model=EntityOut)
async def get_entity(entity_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Entity).where(Entity.id == entity_id))
    entity = result.scalar_one_or_none()
    if not entity:
        raise HTTPException(status_code=404, detail="Entity not found")
    return entity


@router.delete("/{entity_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_entity(entity_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Entity).where(Entity.id == entity_id))
    entity = result.scalar_one_or_none()
    if not entity:
        raise HTTPException(status_code=404, detail="Entity not found")
    await db.delete(entity)
    await db.commit()
