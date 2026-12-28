# TRINETHRA — Intelligent AI Investigation Platform (Backend)

Backend API for Karnataka State Police — built with **FastAPI** and **Zoho Catalyst**.

---

## Clean Architecture Flow
```
Routes ➔ Services ➔ Repositories ➔ CatalystService ➔ Zoho Catalyst Data Store
```

| Layer | Responsibility |
|-------|---------------|
| **Routes** | HTTP parsing, Pydantic validation, response formatting |
| **Services** | Business logic, orchestration, chatbot gateway |
| **Repositories** | ZCQL queries, Data Store CRUD — no raw SQL leaks upward |
| **CatalystService** | Thin wrapper around `zcatalyst-sdk` |

## Quick Start

```bash
# 1. Navigate to the project directory
cd trinethra-backend

# 2. Create virtual environment
python -m venv .venv
.venv\Scripts\activate   # Windows

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure environment
copy .env.example .env
# Edit .env with your Zoho Catalyst credentials

# 5. Run development server
uvicorn app.main:app --reload --port 8000
```

## API Documentation

Once running, visit:
- **Swagger UI**: [http://localhost:8000/docs](http://localhost:8000/docs)
- **ReDoc**: [http://localhost:8000/redoc](http://localhost:8000/redoc)

## Unified Response Formats

### Success Response:
```json
{
  "success": true,
  "message": "Resource retrieved successfully",
  "data": { ... }
}
```

### Error Response:
```json
{
  "success": false,
  "message": "Resource not found",
  "errorCode": "NOT_FOUND",
  "timestamp": "2026-07-20T12:00:00.000000+00:00",
  "path": "/api/v1/cases/999"
}
```

## Directory Structure

```
backend/
  requirements.txt
  .env.example
  README.md
  app/
    config.py
    catalyst_client.py
    dependencies.py
    middleware/
      security.py
      rate_limit.py
    exceptions/
      handler.py
    logging/
      config.py
    utils/
      sanitizer.py
```
