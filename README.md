# BotCiCi - Craft Village Chatbot 🎨

AI-powered chatbot connecting fashion designers with Vietnamese traditional craft villages.

## Tech Stack

- **FastAPI** - Modern Python web framework
- **LangChain** - LLM orchestration
- **Google Gemini Flash** - AI model
- **PostgreSQL + pgvector** - Database with vector search
- **sentence-transformers** - Local embeddings

## Quick Start

### Prerequisites

- Python 3.11+
- PostgreSQL with pgvector extension
- Google Gemini API key

### Setup

1. **Clone and setup environment**
   ```bash
   cd craft-chatbot
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   pip install -r requirements.txt
   ```

2. **Configure environment**
   ```bash
   cp .env.example .env
   # Edit .env with your Gemini API key and database URL
   ```

3. **Run the server**
   ```bash
   uvicorn app.main:app --reload --port 8000
   ```

4. **Verify it's running**
   ```bash
   curl http://localhost:8000/health
   ```

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/health` | Health check |
| POST | `/api/chat` | Send message (coming soon) |

## Docker

```bash
docker build -t botcici .
docker run -p 8000:8000 --env-file .env botcici
```

## Project Structure

```
craft-chatbot/
├── app/
│   ├── __init__.py
│   ├── main.py          # FastAPI app
│   ├── config.py        # Settings
│   ├── api/             # API routes
│   ├── services/        # Business logic
│   ├── models/          # Database models
│   └── db/              # Database connection
├── requirements.txt
├── Dockerfile
└── README.md
```

## Related Services

- **craft-connect-be** (Java/Spring Boot) - Main backend on port 8080
- **BotCiCi** (Python/FastAPI) - Chatbot service on port 8000

Both services share the same PostgreSQL database.
