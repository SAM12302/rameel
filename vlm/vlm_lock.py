"""Lock mechanism for sequential VLM model inference.

This module provides a global lock to ensure sequential processing
of VLM model inferences, preventing CUDA OOM errors.
"""
import asyncio
from typing import Optional

# Global lock for VLM inference - ensures only one inference at a time
_vlm_lock: Optional[asyncio.Lock] = None


def get_vlm_lock() -> asyncio.Lock:
    """Get or create the VLM inference lock.

    Returns:
        asyncio.Lock: The global VLM inference lock.
    """
    global _vlm_lock
    if _vlm_lock is None:
        _vlm_lock = asyncio.Lock()
    return _vlm_lock
