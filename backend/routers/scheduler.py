"""
Scheduler management endpoints.
"""
import logging
from fastapi import APIRouter, HTTPException

from services import scheduler_service as scheduler

log = logging.getLogger(__name__)
router = APIRouter()


@router.get("/scheduler/status")
async def get_scheduler_status():
    """Return current scheduler state."""
    info = scheduler.get_status()
    return {
        "active": info["active"],
        "currently_running": info["is_running"],
        "last_run": info["last_run"],
        "total_runs": info["total_runs"],
    }


@router.post("/scheduler/run")
async def trigger_run():
    """Trigger an immediate fetch+analyze cycle."""
    result = await scheduler.run_once()
    if result["status"] == "error":
        raise HTTPException(status_code=500, detail=str(result.get("error", "Unknown error")))
    return {
        "message": "Run completed" if result["status"] == "completed" else "Run skipped",
        **result,
    }


@router.post("/scheduler/start")
async def start_scheduler(interval_minutes: int = 60):
    """Start the periodic scheduler."""
    if interval_minutes < 5:
        raise HTTPException(status_code=400, detail="Min interval is 5 minutes")
    scheduler.start_scheduler(interval_minutes=interval_minutes)
    return {"message": f"Scheduler started (interval={interval_minutes}m)"}


@router.post("/scheduler/stop")
async def stop_scheduler():
    """Stop the periodic scheduler."""
    scheduler.stop_scheduler()
    return {"message": "Scheduler stopped"}
