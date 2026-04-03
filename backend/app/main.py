"""
FastAPI application entry point.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title="QE RAG Chatbot API",
    description="AI-Powered Quality Engineering Assistant",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:8000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Import routers
try:
    from app.api.v1.endpoints import ingestion
    app.include_router(ingestion.router, prefix="/api/v1/admin", tags=["admin"])
    logger.info("Loaded ingestion router")
except Exception as e:
    logger.error(f"Failed to load ingestion router: {e}")

try:
    from app.api.v1.endpoints import chat
    app.include_router(chat.router, prefix="/api/v1/chat", tags=["chat"])
    logger.info("Loaded chat router")
except Exception as e:
    logger.error(f"Failed to load chat router: {e}")

# Health check endpoint
@app.get("/api/v1/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "service": "qe-chatbot-api",
        "version": "1.0.0"
    }

@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "message": "QE RAG Chatbot API",
        "docs": "/docs",
        "health": "/api/v1/health"
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
