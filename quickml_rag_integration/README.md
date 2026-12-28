# Zoho QuickML RAG Integration Documentation

## Overview
TRINETHRA backend integrates with **Zoho QuickML Retrieval-Augmented Generation (RAG)** to provide conversational AI intelligence for Karnataka State Police (KSP) officers, analyzing case histories, crime patterns, penal code queries, and witness dossiers.

---

## 1. API Endpoints

- **`POST /api/chat/ask`** (and `POST /api/v1/chat/ask`)
  - **Headers**:
    - `Authorization: Bearer <JWT_TOKEN>`
    - `Content-Type: application/json`
  - **Request Body**:
    ```json
    {
      "query": "Summarize cases involving organized vehicle theft in Haveri"
    }
    ```
    *(Also supports `{"message": "..."}` and optional `{"context": {...}}`)*
  - **Response (200 OK)**:
    ```json
    {
      "success": true,
      "message": "Response generated successfully",
      "data": {
        "answer": "Generated AI answer from QuickML RAG...",
        "response": "Generated AI answer from QuickML RAG...",
        "sources": [
          "Case HAV-U69/2020/000001: Brief facts...",
          "Karnataka Police Case Dossier: Section 379 IPC..."
        ]
      }
    }
    ```

---

## 2. Zoho QuickML Response Parsing

The service inspects and extracts responses conforming to the QuickML specification:
- **Answer**: Extracted directly from `response.data[].output[].content` (with fallback to `data[].answer`, `output`, or top-level `answer`).
- **Sources**: Extracted from `response.data[].source_documents` or `references`.

---

## 3. Required Environment Variables

To activate the live QuickML RAG pipeline, configure these environment variables in your AppSail environment or `.env` file:

| Variable | Description | Example |
|---|---|---|
| `QUICKML_ENDPOINT_URL` | Zoho QuickML RAG model prediction endpoint | `https://quickml.zoho.in/api/v1/predict/YOUR_MODEL_ID` |
| `QUICKML_ENDPOINT_KEY` | Model endpoint authentication key | `qk_live_...` |
| `QUICKML_ORG_ID` | Zoho Organization ID | `60073907104` |
| `QUICKML_CLIENT_ID` | Zoho OAuth Client ID | `1000.XXXXXX` |
| `QUICKML_CLIENT_SECRET` | Zoho OAuth Client Secret | `xxxxxxxxxxxxxxxx` |
| `QUICKML_REFRESH_TOKEN` | Zoho OAuth Refresh Token with QuickML scope | `1000.yyyyyyyyyyy` |
| `QUICKML_TOKEN_URL` | OAuth token exchange endpoint | `https://accounts.zoho.in/oauth/v2/token` |
| `CHATBOT_TIMEOUT` | Query timeout in seconds (default: 25) | `25` |

---

## 4. Error Handling
- If credentials or endpoint details are missing, the endpoint returns a clear `503 Service Unavailable`:
  `"Zoho QuickML RAG service is not configured. Missing required environment variables..."`
- If Zoho OAuth refresh fails or times out, an appropriate 503 error is logged and returned without exposing secrets.
