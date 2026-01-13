"""Clinical inference router.

This module provides API endpoints for clinical visit reason
classification and model comparison.
"""
from fastapi import APIRouter, HTTPException
from models import InferenceRequest, CompareModelsRequest
from core.clinical_models_async import (
    classify_visit,
    compare_all_models
)

router = APIRouter(prefix="/api", tags=["clinical"])


@router.post("/inference")
async def inference(request_data: InferenceRequest):
    """Classify clinical visit reason.

    Args:
        request_data: Inference request with visit_reason and model.

    Returns:
        dict: Classification result and model used.

    Raises:
        HTTPException: If input invalid (400), not medical context
                      (400), Ollama connection error (503), or
                      server error (500).
    """
    try:
        visit_reason = request_data.visit_reason
        model_type = request_data.model

        result = await classify_visit(visit_reason, model_type)

        return {
            "inference": result,
            "model": model_type
        }

    except ValueError as ve:
        if "not in medical context" in str(ve):
            raise HTTPException(
                status_code=400,
                detail="not in medical context"
            )
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as connection_error:
        error_str = str(connection_error)
        if ("Connection" in error_str or
                "connect" in error_str.lower()):
            raise HTTPException(
                status_code=503,
                detail=(
                    "Cannot connect to Ollama. Make sure Ollama is "
                    "running on localhost:11434"
                )
            )
        raise
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/compare-models")
async def compare_models(request_data: CompareModelsRequest):
    """Get predictions from all models for comparison.

    Args:
        request_data: Compare request with visit_reason.

    Returns:
        dict: Results and errors dictionaries.

    Raises:
        HTTPException: If input invalid (400), not medical context
                      (400), or server error (500).
    """
    try:
        visit_reason = request_data.visit_reason

        results, errors = await compare_all_models(visit_reason)

        return {
            "results": results,
            "errors": errors
        }

    except ValueError as ve:
        if "not in medical context" in str(ve):
            raise HTTPException(
                status_code=400,
                detail="not in medical context"
            )
        raise HTTPException(status_code=400, detail=str(ve))
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
