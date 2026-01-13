"""VLM image analysis handlers.

This module provides synchronous functions for VLM image analysis
using base and SEAL-trained models.
"""
import os

# VLM Model configuration
VLM_MODELS = {
    'base': {
        'name': 'Qwen3_vl',
        'function': 'analyze_image_base'
    },
    'seal': {
        'name': 'Qwen3_vl(SEAL)',
        'function': 'analyze_image_seal'
    }
    # Add more VLM models here in the future
}


def analyze_image_base(image_path: str) -> str:
    """Analyze image using base VLM model.

    Args:
        image_path: Relative path like 'images/filename.jpg'.

    Returns:
        str: Extracted fields from image as JSON string.

    Raises:
        FileNotFoundError: If image file does not exist.
        Exception: If VLM inference fails.
    """
    # Lazy import to avoid import errors at module load
    from vlm.vlm_models import extract_fields

    # Construct full file path
    base_dir = os.path.dirname(__file__)
    full_image_path = os.path.join(base_dir, '..', image_path)

    # Check if file exists
    if not os.path.exists(full_image_path):
        raise FileNotFoundError(
            f"Image file not found: {full_image_path}"
        )

    # Use base Qwen model
    return extract_fields(full_image_path, model_type="base")


def analyze_image_seal(image_path: str) -> str:
    """Analyze image using SEAL trained VLM model.

    Args:
        image_path: Relative path like 'images/filename.jpg'.

    Returns:
        str: Extracted fields from image as JSON string.

    Raises:
        FileNotFoundError: If image file does not exist.
        Exception: If VLM inference fails.
    """
    # Lazy import to avoid import errors at module load
    from vlm.vlm_models import extract_fields

    # Construct full file path
    base_dir = os.path.dirname(__file__)
    full_image_path = os.path.join(base_dir, '..', image_path)

    # Check if file exists
    if not os.path.exists(full_image_path):
        raise FileNotFoundError(
            f"Image file not found: {full_image_path}"
        )

    # Use SEAL Qwen model
    return extract_fields(full_image_path, model_type="seal")
