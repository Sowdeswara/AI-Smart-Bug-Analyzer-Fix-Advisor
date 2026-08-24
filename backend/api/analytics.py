from fastapi import APIRouter, HTTPException
from services.storage_service import get_analytics_summary

router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get("")
def get_analytics():
    """
    Retrieves the aggregated analytics for all processed bug submissions.
    """
    try:
        summary = get_analytics_summary()
        if "error" in summary:
            raise HTTPException(status_code=500, detail=summary["error"])
        return {"status": "success", "data": summary}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
