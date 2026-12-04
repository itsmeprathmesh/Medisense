"""FastAPI application entry point for the MediSense AI prototype."""

import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from app.api import router

app = FastAPI(
    title="MediSense AI API",
    version="0.1.0",
    description="Local research prototype API. Not for diagnosis or emergency dispatch.",
)

allowed_origins = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ORIGINS",
        "http://127.0.0.1:3000,http://localhost:3000",
    ).split(",")
    if origin.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["Content-Type"],
)


class HealthResponse(BaseModel):
    status: str
    service: str
    prototype: bool


@app.get("/api/health", response_model=HealthResponse, tags=["system"])
async def health() -> HealthResponse:
    """Return process health without collecting or exposing user data."""
    return HealthResponse(status="ok", service="medisense-api", prototype=True)


app.include_router(router, prefix="/api")
