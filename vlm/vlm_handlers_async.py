"""Async VLM image analysis handlers with sequential processing lock.

This module provides async wrappers for VLM image analysis that use
a lock to ensure sequential processing and prevent CUDA OOM errors.
"""
import os
import uuid
import asyncio
from vlm.vlm_lock import get_vlm_lock
from vlm.vlm_handlers import (
    analyze_image_base,
    analyze_image_seal,
    VLM_MODELS
)


async def analyze_image_base_async(
    image_path: str,
    request_id: str = None
) -> str:
    """Analyze image using base VLM model (sequential, locked).

    Each request is isolated by request_id and image_path.
    The lock ensures sequential processing but each request
    maintains its own context.

    Args:
        image_path: Relative path to image file.
        request_id: Optional unique identifier for this request.

    Returns:
        str: Extracted fields from image.

    Raises:
        Exception: If VLM inference fails.
    """
    if request_id is None:
        request_id = str(uuid.uuid4())[:8]

    lock = get_vlm_lock()
    print(
        f"[Request {request_id}] Acquiring VLM lock "
        f"for image: {image_path}"
    )
    async with lock:
        print(f"[Request {request_id}] Processing VLM inference...")
        try:
            # Run in executor to avoid blocking event loop
            loop = asyncio.get_event_loop()
            result = await loop.run_in_executor(
                None,
                analyze_image_base,
                image_path
            )
            print(f"[Request {request_id}] VLM inference completed")
            return result
        except Exception as e:
            print(f"[Request {request_id}] VLM inference failed: {e}")
            raise


async def analyze_image_seal_async(
    image_path: str,
    request_id: str = None
) -> str:
    """Analyze image using SEAL trained VLM model (sequential, locked).

    Each request is isolated by request_id and image_path.
    The lock ensures sequential processing but each request
    maintains its own context.

    Args:
        image_path: Relative path to image file.
        request_id: Optional unique identifier for this request.

    Returns:
        str: Extracted fields from image.

    Raises:
        Exception: If VLM inference fails.
    """
    if request_id is None:
        request_id = str(uuid.uuid4())[:8]

    lock = get_vlm_lock()
    print(
        f"[Request {request_id}] Acquiring VLM lock "
        f"for image: {image_path}"
    )
    async with lock:
        print(f"[Request {request_id}] Processing VLM inference...")
        try:
            # Run in executor to avoid blocking event loop
            loop = asyncio.get_event_loop()
            result = await loop.run_in_executor(
                None,
                analyze_image_seal,
                image_path
            )
            print(f"[Request {request_id}] VLM inference completed")
            return result
        except Exception as e:
            print(f"[Request {request_id}] VLM inference failed: {e}")
            raise


async def analyze_image_async(
    image_path: str,
    model_type: str,
    request_id: str = None
) -> str:
    """Analyze image using specified model type (sequential, locked).

    Each request maintains its own image_path, model_type, and
    request_id.

    Args:
        image_path: Relative path to image file.
        model_type: Model type to use ('base' or 'seal').
        request_id: Optional unique identifier for this request.

    Returns:
        str: Extracted fields from image.

    Raises:
        ValueError: If model_type is unknown.
        Exception: If VLM inference fails.
    """
    if request_id is None:
        request_id = str(uuid.uuid4())[:8]

    if model_type == 'base':
        return await analyze_image_base_async(image_path, request_id)
    elif model_type == 'seal':
        return await analyze_image_seal_async(image_path, request_id)
    else:
        raise ValueError(f'Unknown model type: {model_type}')


async def compare_all_vlm_models_async(
    image_path: str,
    request_id: str = None
):
    """Get predictions from all VLM models for comparison (sequential).

    All models process the SAME image_path for this request.
    The request_id ensures we can track this specific comparison
    request.

    Args:
        image_path: Relative path to image file.
        request_id: Optional unique identifier for this request.

    Returns:
        Tuple[Dict, Dict]: (results, errors) tuple where results
        contains model predictions and errors contains any
        exceptions.
    """
    if request_id is None:
        request_id = str(uuid.uuid4())[:8]

    results = {}
    errors = {}

    # Process models sequentially to avoid CUDA OOM
    for model_id, model_info in VLM_MODELS.items():
        try:
            if model_info['function'] == 'analyze_image_base':
                result = await analyze_image_base_async(
                    image_path,
                    request_id
                )
            elif model_info['function'] == 'analyze_image_seal':
                result = await analyze_image_seal_async(
                    image_path,
                    request_id
                )
            else:
                result = None

            if result:
                results[model_id] = {
                    'name': model_info['name'],
                    'prediction': result
                }
        except Exception as e:
            errors[model_id] = str(e)

    return results, errors
