# SEAL Platform API

FastAPI-based backend API for the SEAL (Structured Extraction and Analysis Language) Platform - a healthcare visit reason classification and vision language model system.

## Features

- **Clinical Visit Classification**: Classify medical visit reasons using multiple ML models
- **Vision Language Models**: Analyze images (e.g., driver's licenses) using VLM models
- **User Authentication**: Secure user registration, login, and session management
- **Excel Data Management**: Load and query clinical and VLM data from Excel files
- **Security**: Comprehensive security features including rate limiting, input validation, and secure file uploads

## Tech Stack

- **Framework**: FastAPI 0.104.1
- **Server**: Uvicorn (ASGI)
- **Database**: SQLite (via aiosqlite)
- **Authentication**: bcrypt for password hashing
- **Validation**: Pydantic models
- **ML Models**: Ollama (Llama, Qwen models)

## Project Structure

```
frontend/
├── api.py                 # Main FastAPI application
├── config.py              # Configuration settings
├── models.py              # Pydantic request/response models
├── dependencies.py        # Shared FastAPI dependencies
│
├── core/                  # Core business logic
│   ├── database_async.py      # Database operations
│   ├── auth_utils_async.py     # Authentication utilities
│   ├── clinical_models_async.py # Clinical model classification
│   └── excel_loader.py         # Excel data loading
│
├── middleware/            # Middleware components
│   └── security_middleware.py  # Security headers & input sanitization
│
├── routers/               # API route handlers
│   ├── auth.py            # Authentication routes
│   ├── clinical.py        # Clinical inference routes
│   ├── excel.py           # Excel data routes
│   └── vlm.py             # VLM (Vision Language Model) routes
│
├── vlm/                   # VLM-specific modules
│   ├── vlm_handlers_async.py  # Async VLM handlers
│   ├── vlm_handlers.py        # Sync VLM handlers
│   ├── vlm_lock.py            # VLM processing lock
│   └── vlm_models.py          # VLM model utilities
│
├── css/                   # Stylesheets
├── js/                    # JavaScript files
├── html/                  # HTML templates
├── data/                  # Data files (Excel)
├── images/                # Image assets
├── uploads/               # User uploaded files
└── testing/               # Test files
```

## Setup

### Prerequisites

- Python 3.8+
- Ollama running on `localhost:11434`
- Required Ollama models:
  - `llama3.2:1b-instruct-fp16` (clinical base model)
  - `clinical-classifier:latest` (clinical SEAL model)
  - `qwen3:14b-fp16` (guardrail model)
  - VLM models (for vision tasks)

### Installation

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Ensure Ollama is running:
```bash
ollama serve
```

3. Start the API server:
```bash
./run_backend.sh
```

Or manually:
```bash
uvicorn api:app --host 0.0.0.0 --port 5000 --reload
```

## API Endpoints

### Authentication
- `POST /api/signup` - User registration
- `POST /api/login` - User authentication
- `POST /api/logout` - User logout
- `GET /api/verify-session` - Session verification
- `GET /api/user-info` - Get current user info

### Clinical Inference
- `POST /api/inference` - Classify clinical visit reason
- `POST /api/compare-models` - Compare all clinical models

### Excel Data
- `GET /api/excel-data` - Get clinical Excel data list
- `POST /api/excel-category` - Get category for clean_reason
- `GET /api/vlm-excel-data` - Get VLM Excel data list

### Vision Language Models
- `POST /api/vlm-inference` - Analyze image with VLM
- `POST /api/vlm-compare-models` - Compare all VLM models
- `POST /api/vlm-upload-image` - Upload image for analysis
- `GET /uploads/{filename}` - Serve uploaded files

### Health Check
- `GET /health` - API health status

## API Documentation

FastAPI automatically generates interactive API documentation:
- **Swagger UI**: http://localhost:5000/docs
- **ReDoc**: http://localhost:5000/redoc

## Security Features

### Implemented Security
- ✅ **Security Headers**: X-Content-Type-Options, X-Frame-Options, X-XSS-Protection
- ✅ **Request Size Limits**: Maximum 10MB per request
- ✅ **Input Validation**: Pydantic models with sanitization
- ✅ **File Upload Security**: Filename sanitization, extension validation, size limits
- ✅ **Password Hashing**: bcrypt with salt
- ✅ **Session Management**: Secure session tokens
- ✅ **Rate Limiting**: 10 attempts per 15 minutes per IP/username
- ✅ **Account Lockout**: 5 failed attempts = 30 minute lockout
- ✅ **SQL Injection Prevention**: Parameterized queries

## Configuration

### Environment Variables
- `ALLOWED_ORIGINS` - CORS allowed origins (default: "*")
- `ENABLE_HTTPS` - Enable HSTS header (default: "false")

### File Upload Settings
- Maximum file size: 10MB
- Allowed extensions: PNG, JPG, JPEG, GIF, WebP, BMP
- Upload directory: `uploads/`

## Usage Examples

### Clinical Inference
```bash
curl -X POST http://localhost:5000/api/inference \
  -H "Content-Type: application/json" \
  -d '{"visit_reason": "chest pain", "model": "base"}'
```

### User Login
```bash
curl -X POST http://localhost:5000/api/login \
  -H "Content-Type: application/json" \
  -d '{"username": "user", "password": "pass"}'
```

## Development

### Code Organization
- **OOP Design**: Classes for DatabaseManager, AuthManager, ExcelLoader, ClinicalModelClassifier
- **Router Pattern**: Separate routers for each domain (auth, clinical, excel, vlm)
- **Dependency Injection**: FastAPI dependencies for authentication
- **Middleware**: Security middleware for headers and request validation

### Running Tests
```bash
cd testing
python test_rate_limiting.py
```

## Production Deployment

1. Set production CORS origins:
```bash
export ALLOWED_ORIGINS="https://yourdomain.com"
```

2. Enable HTTPS and secure cookies:
```python
# In routers/auth.py, set secure=True for cookies
secure=True  # Change from False
```

3. Run with multiple workers:
```bash
uvicorn api:app --host 0.0.0.0 --port 5000 --workers 4
```

## License

[Add your license here]

## Support

For issues or questions, please contact [your contact info]

