"""
Batch import endpoints for onboarding entities + aspects in bulk.
Supports CSV and JSON upload with preview and transactional insert.
"""
import csv
import io
import json
import logging
from typing import List, Optional
from uuid import uuid4

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from models import Entity, Aspect

log = logging.getLogger(__name__)
router = APIRouter()


# ── Data Models ─────────────────────────────────────────────

class AspectInput:
    label: str
    description: str
    keywords: str  # comma-separated

class EntityInput:
    name: str
    aliases: str  # comma-separated
    aspects: List[AspectInput]


# ── Parsers ─────────────────────────────────────────────────

def parse_csv(content: str) -> List[dict]:
    """Parse CSV content. Expected columns: name, aliases, aspect_label, aspect_description, aspect_keywords."""
    reader = csv.DictReader(io.StringIO(content))
    rows = list(reader)
    if not rows:
        raise HTTPException(400, "CSV file is empty")
    expected = {"name", "aliases", "aspect_label", "aspect_description", "aspect_keywords"}
    got = set(rows[0].keys())
    missing = expected - got
    if missing:
        raise HTTPException(400, f"CSV missing columns: {', '.join(sorted(missing))}. "
                                 f"Expected: name, aliases, aspect_label, aspect_description, aspect_keywords")
    return rows


def parse_json(content: str) -> List[dict]:
    """Parse JSON content. Expected format: list of objects with name, aliases, aspects[]."""
    try:
        data = json.loads(content)
    except json.JSONDecodeError as e:
        raise HTTPException(400, f"Invalid JSON: {e}")
    if not isinstance(data, list):
        raise HTTPException(400, "JSON must be an array of entity objects")
    for item in data:
        if not isinstance(item, dict):
            raise HTTPException(400, "Each item must be an object")
        if "name" not in item:
            raise HTTPException(400, f"Missing 'name' field in item: {json.dumps(item)[:100]}")
        if "aspects" in item and not isinstance(item["aspects"], list):
            raise HTTPException(400, f"'aspects' must be an array in item: {item.get('name', 'unknown')}")
    return data


def normalize_rows(rows: List[dict], format: str) -> List[dict]:
    """Normalize parsed rows into a standard structure: { name, aliases, aspects: [{label, description, keywords}] }."""
    if format == "csv":
        # Group by name
        entities_map: dict = {}
        for row in rows:
            name = row["name"].strip()
            if not name:
                continue
            if name not in entities_map:
                entities_map[name] = {
                    "name": name,
                    "aliases": row.get("aliases", "").strip(),
                    "aspects": [],
                }
            aspect_label = row.get("aspect_label", "").strip()
            if aspect_label:
                entities_map[name]["aspects"].append({
                    "label": aspect_label,
                    "description": row.get("aspect_description", "").strip(),
                    "keywords": row.get("aspect_keywords", "").strip(),
                })
        return list(entities_map.values())
    else:
        # JSON: already structured
        result = []
        for item in rows:
            entity = {
                "name": item["name"].strip(),
                "aliases": item.get("aliases", "").strip(),
                "aspects": [],
            }
            for asp in item.get("aspects", []):
                entity["aspects"].append({
                    "label": asp.get("label", "").strip(),
                    "description": asp.get("description", "").strip(),
                    "keywords": asp.get("keywords", "").strip(),
                })
            result.append(entity)
        return result


# ── Preview ─────────────────────────────────────────────────

def build_preview(normalized: List[dict]) -> dict:
    """Build a preview summary of what will be imported."""
    total_entities = len(normalized)
    total_aspects = sum(len(e["aspects"]) for e in normalized)
    # Sample first 10 entities
    sample = []
    for e in normalized[:10]:
        sample.append({
            "name": e["name"],
            "aliases": e["aliases"],
            "aspect_labels": [a["label"] for a in e["aspects"]],
            "aspect_count": len(e["aspects"]),
        })
    return {
        "total_entities": total_entities,
        "total_aspects": total_aspects,
        "sample": sample,
    }


# ── Insert ──────────────────────────────────────────────────

async def insert_entities(normalized: List[dict], db: AsyncSession) -> dict:
    """Insert entities and aspects in a single transaction. Rollback on failure."""
    inserted_entities = 0
    inserted_aspects = 0
    errors = []

    try:
        for entry in normalized:
            name = entry["name"]
            if not name:
                errors.append("Skipped entry with empty name")
                continue

            # Check for duplicate by name
            existing = await db.execute(
                select(Entity).where(Entity.name == name)
            )
            existing_entity = existing.scalar_one_or_none()

            if existing_entity:
                entity = existing_entity
            else:
                entity = Entity(
                    id=str(uuid4()),
                    name=name,
                    aliases=entry.get("aliases", ""),
                    normalized=name.lower().strip(),
                )
                db.add(entity)
                inserted_entities += 1

            # Add aspects
            for asp in entry.get("aspects", []):
                label = asp.get("label", "").strip()
                if not label:
                    continue
                # Check for duplicate aspect label on same entity
                existing_aspect = await db.execute(
                    select(Aspect).where(
                        Aspect.entity_id == entity.id,
                        Aspect.label == label,
                    )
                )
                if existing_aspect.scalar_one_or_none():
                    continue

                aspect = Aspect(
                    id=str(uuid4()),
                    entity_id=entity.id,
                    label=label,
                    description=asp.get("description", ""),
                    keywords=asp.get("keywords", ""),
                )
                db.add(aspect)
                inserted_aspects += 1

        await db.commit()
        return {
            "success": True,
            "inserted_entities": inserted_entities,
            "inserted_aspects": inserted_aspects,
            "total_entities_in_file": len(normalized),
            "errors": errors,
        }
    except Exception as e:
        await db.rollback()
        log.error("Import transaction failed: %s", e)
        raise HTTPException(500, f"Import failed, transaction rolled back: {e}")


# ── Endpoints ───────────────────────────────────────────────

@router.post("/import/preview")
async def preview_import(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
):
    """Preview parsed entities and aspects from uploaded file without importing."""
    content = await file.read()
    text = content.decode("utf-8")

    if file.filename and file.filename.endswith(".json"):
        format = "json"
    else:
        format = "csv"

    try:
        if format == "csv":
            raw = parse_csv(text)
        else:
            raw = parse_json(text)

        normalized = normalize_rows(raw, format)
        preview = build_preview(normalized)

        return {
            "filename": file.filename,
            "format": format,
            "preview": preview,
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(400, f"Failed to parse file: {e}")


@router.post("/import/csv")
async def import_csv(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
):
    """Import entities and aspects from a CSV file."""
    if not file.filename or not file.filename.endswith(".csv"):
        raise HTTPException(400, "File must have .csv extension")

    content = await file.read()
    text = content.decode("utf-8")
    raw = parse_csv(text)
    normalized = normalize_rows(raw, "csv")
    return await insert_entities(normalized, db)


@router.post("/import/json")
async def import_json(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
):
    """Import entities and aspects from a JSON file."""
    if not file.filename or not file.filename.endswith(".json"):
        raise HTTPException(400, "File must have .json extension")

    content = await file.read()
    text = content.decode("utf-8")
    raw = parse_json(text)
    normalized = normalize_rows(raw, "json")
    return await insert_entities(normalized, db)
