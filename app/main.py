from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from sqlalchemy import text
from app.config import get_settings
from app.db import engine
from app.api.chat import router as chat_router
from app.api.admin import router as admin_router

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifecycle management for the application."""
    # Startup
    print("🚀 BotCiCi is starting up...")
    
    # Test database connection
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        print("✅ Database connection successful")
    except Exception as e:
        print(f"❌ Database connection failed: {e}")
    
    # Check Gemini API key
    if settings.gemini_api_key:
        print("✅ Gemini API key configured")
    else:
        print("⚠️  Gemini API key not set - chat will not work")
    
    yield
    
    # Shutdown
    print("👋 BotCiCi is shutting down...")


app = FastAPI(
    title="BotCiCi - Craft Village Chatbot",
    description="AI-powered chatbot connecting designers with Vietnamese craft villages",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS middleware for frontend integration
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",  # Vite dev server
        "http://localhost:3000",  # Alternative dev server
        "http://localhost:8080",  # Backend server
        "*"  # Allow all for development (configure for production)
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(chat_router)
app.include_router(admin_router)


@app.get("/health")
async def health_check():
    """Health check endpoint for container orchestration."""
    return {
        "status": "healthy",
        "service": "BotCiCi",
        "version": "1.0.0"
    }


@app.get("/")
async def root():
    """Root endpoint with service info."""
    return {
        "message": "Welcome to BotCiCi! 🎨",
        "description": "Craft Village Chatbot - Connecting designers with Vietnamese artisans",
        "docs": "/docs",
        "health": "/health",
        "chat": "/api/chat"
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug
    )
