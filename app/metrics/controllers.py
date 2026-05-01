"""Metrics API endpoints"""

from fastapi import APIRouter, HTTPException
from typing import Dict
from app.metrics.service import metrics_service

router = APIRouter(prefix="/metrics", tags=["metrics"])

@router.get("/summary")
async def get_metrics_summary() -> Dict:
    """
    Get overall system metrics summary
    
    Returns:
    - Inference performance (latency, FPS, confidence scores)
    - Detection accuracy (precision, recall, F1-score, false positive/negative rates)
    - Persistence metrics
    - Uptime
    """
    try:
        return metrics_service.get_summary()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/timeseries")
async def get_time_series(minutes: int = 10) -> Dict:
    """
    Get time series metrics for the last N minutes
    
    Parameters:
    - minutes: Number of minutes to retrieve (default: 10)
    
    Returns:
    - Inference time series data
    - Detection time series data
    """
    if minutes < 1 or minutes > 1440:
        raise HTTPException(status_code=400, detail="Minutes must be between 1 and 1440")
    
    try:
        return metrics_service.get_time_series(minutes)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/reset")
async def reset_metrics() -> Dict:
    """
    Reset all metrics (admin only)
    
    Returns:
    - Confirmation message
    """
    try:
        metrics_service.reset()
        return {"message": "Metrics reset successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
