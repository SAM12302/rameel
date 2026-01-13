"""FastAPI main application for SEAL Platform API.

This module initializes the FastAPI application, configures middleware,
and sets up all API routers.
"""
import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from middleware.security_middleware import (
    SecurityHeadersMiddleware,
    RequestSizeLimitMiddleware
)
from routers import auth, clinical, excel, vlm
from core.database_async import (
    init_db_async,
    cleanup_expired_sessions_async
)
from core.excel_loader import (
    load_excel_data,
    load_vlm_excel_data
)

app = FastAPI(title="SEAL Platform API", version="1.0.0")

# Security middleware
app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(
    RequestSizeLimitMiddleware,
    max_size=10 * 1024 * 1024  # 10MB
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify exact origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth.router)
app.include_router(clinical.router)
app.include_router(excel.router)
app.include_router(vlm.router)


@app.on_event("startup")
async def startup_event():
    """Initialize data on startup.

    Sets working directory, loads Excel data, initializes database,
    and cleans up expired sessions.
    """
    frontend_dir = os.path.dirname(os.path.abspath(__file__))
    os.chdir(frontend_dir)
    print(f"Working directory set to: {os.getcwd()}")

    print("Loading Excel data...")
    result1 = load_excel_data()
    print(f"Clinical Excel data loaded: {result1}")

    print("Loading VLM Excel data...")
    result2 = load_vlm_excel_data()
    print(f"VLM Excel data loaded: {result2}")

    await init_db_async()
    await cleanup_expired_sessions_async()
    print("SEAL Platform API started successfully")
    print("Database initialized")


@app.get("/health")
async def health():
    """Health check endpoint.

    Returns:
        dict: Status indicator with "ok" key.
    """
    return {"status": "ok"}


if __name__ == '__main__':
    import uvicorn
    print("Starting API server on http://localhost:5000")
    print("Make sure Ollama is running on "
          "http://localhost:11434")
    uvicorn.run(app, host="0.0.0.0", port=5000, reload=True)
