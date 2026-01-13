"""Excel data router.

This module provides API endpoints for accessing Excel data
for clinical and VLM use cases.
"""
from fastapi import APIRouter, HTTPException
from models import ExcelCategoryRequest
from core.excel_loader import (
    get_excel_data_list,
    get_excel_category,
    get_vlm_excel_data_list
)

router = APIRouter(prefix="/api", tags=["excel"])


@router.get("/excel-data")
async def get_excel_data():
    """Get list of clean_reason options from Excel file.

    Returns:
        dict: Dictionary with 'data' key containing list of
        clean_reason options.

    Raises:
        HTTPException: If Excel data cannot be loaded (500).
    """
    try:
        data_list = get_excel_data_list()
        if data_list is None:
            raise HTTPException(
                status_code=500,
                detail=(
                    "Failed to load Excel data. "
                    "Check server logs."
                )
            )
        return {"data": data_list}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error loading Excel data: {str(e)}"
        )


@router.post("/excel-category")
async def get_excel_category_route(
    request_data: ExcelCategoryRequest
):
    """Get the actual category for a selected clean_reason.

    Args:
        request_data: Request with clean_reason to look up.

    Returns:
        dict: Category and clean_reason.

    Raises:
        HTTPException: If clean_reason not found (404) or server
                      error (500).
    """
    try:
        clean_reason = request_data.clean_reason

        category = get_excel_category(clean_reason)

        if category is None:
            raise HTTPException(
                status_code=404,
                detail="clean_reason not found"
            )

        return {
            "category": category,
            "clean_reason": clean_reason
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/vlm-excel-data")
async def get_vlm_excel_data():
    """Get list of image options from VLM Excel file.

    Returns:
        dict: Dictionary with 'data' key containing list of
        image options with groundtruth fields.

    Raises:
        HTTPException: If VLM Excel data cannot be loaded (500).
    """
    try:
        data_list = get_vlm_excel_data_list()
        if data_list is None:
            raise HTTPException(
                status_code=500,
                detail=(
                    "Failed to load VLM Excel data. "
                    "Check server logs."
                )
            )
        return {"data": data_list}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error loading VLM Excel data: {str(e)}"
        )
