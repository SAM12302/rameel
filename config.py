"""Configuration settings for the SEAL Platform API.

This module contains configuration constants for file uploads,
allowed file types, and file size limits.
"""
import os

# File upload configuration
UPLOAD_FOLDER = os.path.join(
    os.path.dirname(__file__),
    'uploads'
)
ALLOWED_EXTENSIONS = {
    'png', 'jpg', 'jpeg', 'gif', 'webp', 'bmp'
}
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB

# Create uploads directory if it doesn't exist
os.makedirs(UPLOAD_FOLDER, exist_ok=True)


def allowed_file(filename: str) -> bool:
    """Check if file extension is allowed.

    Args:
        filename: The filename to check.

    Returns:
        bool: True if file extension is allowed, False otherwise.
    """
    return (
        '.' in filename and
        filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS
    )
