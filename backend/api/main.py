from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import logging
import math
import json
from typing import Any

from backend.config import settings


def sanitize_floats(obj: Any) -> Any:
    """Recursively replace NaN and Inf float values with None."""
    if isinstance(obj, float):
        if math.isnan(obj) or math.isinf(obj):
            return None
        return obj
    elif isinstance(obj, dict):
        return {k: sanitize_floats(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [sanitize_floats(item) for item in obj]
    return obj


class NaNSafeJSONResponse(JSONResponse):
    """Custom JSON response that handles NaN and Inf float values."""

    def render(self, content: Any) -> bytes:
        sanitized = sanitize_floats(content)
        return json.dumps(
            sanitized,
            ensure_ascii=False,
            allow_nan=False,
            separators=(",", ":"),
        ).encode("utf-8")


from backend.models.database import init_db
from backend.api.routes import stocks_router, predictions_router, models_router

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title="Stock Price Predictor API",
    description="ML-powered stock price prediction API",
    version="0.1.0",
    default_response_class=NaNSafeJSONResponse
)

# Configure CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def startup_event():
    """Initialize database on startup."""
    logger.info("Initializing database...")
    init_db()
    logger.info("Database initialized")


@app.get("/")
async def root():
    """Root endpoint with API info."""
    return {
        "name": "Stock Price Predictor API",
        "version": "0.1.0",
        "docs": "/docs",
        "endpoints": {
            "stocks": f"{settings.api_prefix}/stocks",
            "predictions": f"{settings.api_prefix}/predictions",
            "models": f"{settings.api_prefix}/models"
        }
    }


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy"}


# Include routers
app.include_router(stocks_router, prefix=settings.api_prefix)
app.include_router(predictions_router, prefix=settings.api_prefix)
app.include_router(models_router, prefix=settings.api_prefix)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
