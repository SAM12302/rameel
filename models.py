"""Pydantic models for request/response validation.

This module defines all Pydantic models used for request validation
and response serialization across the API.
"""
from pydantic import BaseModel, EmailStr, field_validator
from middleware.security_middleware import sanitize_input


class InferenceRequest(BaseModel):
    """Request model for clinical visit inference.

    Attributes:
        visit_reason: The clinical visit reason to classify.
        model: Model type to use ('base' or 'seal').
    """
    visit_reason: str
    model: str = "base"

    @field_validator('visit_reason')
    @classmethod
    def validate_visit_reason(cls, v):
        """Validate and sanitize visit_reason field.

        Args:
            v: The visit_reason value to validate.

        Returns:
            str: Sanitized visit_reason.

        Raises:
            ValueError: If visit_reason is empty or invalid.
        """
        if not v or not v.strip():
            raise ValueError('visit_reason cannot be empty')
        sanitized = sanitize_input(v.strip(), max_length=1000)
        if len(sanitized) < 1:
            raise ValueError('visit_reason is invalid')
        return sanitized

    @field_validator('model')
    @classmethod
    def validate_model(cls, v):
        """Validate model type.

        Args:
            v: The model value to validate.

        Returns:
            str: Validated model type.

        Raises:
            ValueError: If model is not in allowed list.
        """
        allowed_models = ['base', 'seal']
        if v not in allowed_models:
            raise ValueError(
                f'model must be one of: {allowed_models}'
            )
        return v


class CompareModelsRequest(BaseModel):
    """Request model for comparing all models.

    Attributes:
        visit_reason: The clinical visit reason to classify.
    """
    visit_reason: str

    @field_validator('visit_reason')
    @classmethod
    def validate_visit_reason(cls, v):
        """Validate and sanitize visit_reason field.

        Args:
            v: The visit_reason value to validate.

        Returns:
            str: Sanitized visit_reason.

        Raises:
            ValueError: If visit_reason is empty or invalid.
        """
        if not v or not v.strip():
            raise ValueError('visit_reason cannot be empty')
        sanitized = sanitize_input(v.strip(), max_length=1000)
        if len(sanitized) < 1:
            raise ValueError('visit_reason is invalid')
        return sanitized


class ExcelCategoryRequest(BaseModel):
    """Request model for getting Excel category.

    Attributes:
        clean_reason: The clean reason to look up.
    """
    clean_reason: str

    @field_validator('clean_reason')
    @classmethod
    def validate_clean_reason(cls, v):
        """Validate and sanitize clean_reason field.

        Args:
            v: The clean_reason value to validate.

        Returns:
            str: Sanitized clean_reason.

        Raises:
            ValueError: If clean_reason is empty or invalid.
        """
        if not v or not v.strip():
            raise ValueError('clean_reason cannot be empty')
        sanitized = sanitize_input(v.strip(), max_length=500)
        if len(sanitized) < 1:
            raise ValueError('clean_reason is invalid')
        return sanitized


class VLMInferenceRequest(BaseModel):
    """Request model for VLM inference.

    Attributes:
        image_path: Path to the image file.
        model: Model type to use ('base' or 'seal').
    """
    image_path: str
    model: str = "base"


class VLMCompareRequest(BaseModel):
    """Request model for comparing VLM models.

    Attributes:
        image_path: Path to the image file.
    """
    image_path: str


class SignupRequest(BaseModel):
    """Request model for user registration.

    Attributes:
        username: Desired username.
        email: User email address.
        password: User password.
    """
    username: str
    email: EmailStr
    password: str


class LoginRequest(BaseModel):
    """Request model for user login.

    Attributes:
        username: User username.
        password: User password.
    """
    username: str
    password: str
