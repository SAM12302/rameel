"""VLM (Vision Language Model) router.

This module provides API endpoints for VLM image analysis,
model comparison, and image upload.
"""
import os
import uuid
import traceback
from fastapi import (
    APIRouter,
    HTTPException,
    Request,
    UploadFile,
    File
)
from fastapi.responses import FileResponse

from models import VLMInferenceRequest, VLMCompareRequest
from config import UPLOAD_FOLDER, MAX_FILE_SIZE, allowed_file
from middleware.security_middleware import sanitize_filename

router = APIRouter(prefix="/api", tags=["vlm"])


@router.post("/vlm-inference")
async def vlm_inference(
    request_data: VLMInferenceRequest,
    request: Request
):
    """Get VLM inference for an image.

    Args:
        request_data: VLM inference request with image_path and
                     model.
        request: FastAPI Request object.

    Returns:
        dict: Inference result and model used.

    Raises:
        HTTPException: If image_path missing (400), VLM models
                      unavailable (503), Ollama connection error
                      (503), or server error (500).
    """
    request_id = str(uuid.uuid4())[:8]

    try:
        from vlm.vlm_handlers_async import analyze_image_async

        image_path = request_data.image_path.strip()
        model_type = request_data.model

        if not image_path:
            raise HTTPException(
                status_code=400,
                detail="image_path is required"
            )

        result = await analyze_image_async(
            image_path,
            model_type,
            request_id
        )

        return {
            "inference": result,
            "model": model_type
        }

    except ImportError as e:
        raise HTTPException(
            status_code=503,
            detail=(
                f"VLM models not available: {str(e)}. "
                "Please check transformers installation."
            )
        )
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
        error_details = traceback.format_exc()
        print(f"VLM Inference Error: {error_details}")
        raise HTTPException(
            status_code=500,
            detail=f"VLM inference failed: {str(e)}"
        )


@router.post("/vlm-compare-models")
async def vlm_compare_models(
    request_data: VLMCompareRequest,
    request: Request
):
    """Get predictions from all VLM models for comparison.

    Args:
        request_data: VLM compare request with image_path.
        request: FastAPI Request object.

    Returns:
        dict: Results and errors dictionaries.

    Raises:
        HTTPException: If image_path missing (400), VLM models
                      unavailable (503), or server error (500).
    """
    request_id = str(uuid.uuid4())[:8]

    try:
        from vlm.vlm_handlers_async import (
            compare_all_vlm_models_async
        )

        image_path = request_data.image_path.strip()

        if not image_path:
            raise HTTPException(
                status_code=400,
                detail="image_path is required"
            )

        results, errors = await compare_all_vlm_models_async(
            image_path,
            request_id
        )

        return {
            "results": results,
            "errors": errors
        }

    except ImportError as e:
        raise HTTPException(
            status_code=503,
            detail=(
                f"VLM models not available: {str(e)}. "
                "Please check transformers installation."
            )
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/vlm-upload-image")
async def vlm_upload_image(image: UploadFile = File(...)):
    """Upload an image file for VLM analysis.

    Args:
        image: Uploaded image file.

    Returns:
        dict: Image path and filename.

    Raises:
        HTTPException: If file invalid (400) or upload fails (500).
    """
    try:
        if not image:
            raise HTTPException(
                status_code=400,
                detail="No image file provided"
            )

        if not image.filename:
            raise HTTPException(
                status_code=400,
                detail="No file selected"
            )

        safe_filename = sanitize_filename(image.filename)

        if not allowed_file(safe_filename):
            raise HTTPException(
                status_code=400,
                detail=(
                    "Invalid file type. Allowed types: "
                    "PNG, JPG, JPEG, GIF, WebP, BMP"
                )
            )

        contents = await image.read()
        file_size = len(contents)

        if file_size == 0:
            raise HTTPException(
                status_code=400,
                detail="File is empty"
            )

        if file_size > MAX_FILE_SIZE:
            max_mb = MAX_FILE_SIZE / (1024 * 1024)
            raise HTTPException(
                status_code=400,
                detail=f"File too large. Maximum size is "
                f"{max_mb:.0f}MB"
            )

        name, ext = os.path.splitext(safe_filename)
        unique_filename = f"{uuid.uuid4().hex}{ext.lower()}"

        file_path = os.path.join(UPLOAD_FOLDER, unique_filename)
        os.makedirs(UPLOAD_FOLDER, exist_ok=True)
        with open(file_path, 'wb') as f:
            f.write(contents)

        relative_path = f"uploads/{unique_filename}"

        return {
            "image_path": relative_path,
            "filename": unique_filename
        }

    except HTTPException:
        raise
    except Exception as e:
        error_details = traceback.format_exc()
        print(f"Error uploading image: {error_details}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to upload image: {str(e)}"
        )


@router.get("/uploads/{filename}")
async def uploaded_file(filename: str):
    """Serve uploaded image files.

    Args:
        filename: Name of the file to serve (URL decoded by FastAPI).

    Returns:
        FileResponse: The image file.

    Raises:
        HTTPException: If filename invalid (400), access denied
                      (403), or file not found (404).
    """
    # FastAPI automatically URL decodes path parameters
    # So filename is already decoded, just sanitize it
    safe_filename = sanitize_filename(filename)

    if '/' in safe_filename or '\\' in safe_filename:
        raise HTTPException(
            status_code=400,
            detail="Invalid filename"
        )

    file_path = os.path.join(UPLOAD_FOLDER, safe_filename)

    if not os.path.abspath(file_path).startswith(
        os.path.abspath(UPLOAD_FOLDER)
    ):
        raise HTTPException(
            status_code=403,
            detail="Access denied"
        )

    if not os.path.exists(file_path):
        # Log for debugging
        print(f"[DEBUG] File not found: {file_path}")
        print(f"[DEBUG] Upload folder: {UPLOAD_FOLDER}")
        print(f"[DEBUG] Upload folder absolute: {os.path.abspath(UPLOAD_FOLDER)}")
        print(f"[DEBUG] Requested filename: {filename}")
        print(f"[DEBUG] Sanitized filename: {safe_filename}")
        print(f"[DEBUG] File path absolute: {os.path.abspath(file_path)}")
        # List files in upload folder for debugging
        if os.path.exists(UPLOAD_FOLDER):
            files = os.listdir(UPLOAD_FOLDER)
            print(f"[DEBUG] Files in upload folder ({len(files)} total): "
                  f"{files[:10]}")  # Show first 10
            # Check if filename exists with different case
            matching_files = [f for f in files if f.lower() == safe_filename.lower()]
            if matching_files:
                print(f"[DEBUG] Found case-insensitive match: {matching_files}")
        raise HTTPException(
            status_code=404,
            detail="File not found"
        )

    # Determine media type based on file extension
    media_type = None
    ext = os.path.splitext(safe_filename)[1].lower()
    if ext in ['.jpg', '.jpeg']:
        media_type = 'image/jpeg'
    elif ext == '.png':
        media_type = 'image/png'
    elif ext == '.gif':
        media_type = 'image/gif'
    elif ext == '.webp':
        media_type = 'image/webp'
    elif ext == '.bmp':
        media_type = 'image/bmp'

    return FileResponse(
        file_path,
        media_type=media_type
    )
