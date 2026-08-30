import os
from enum import Enum
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field


app = FastAPI(
    title="FlyRank LLM Enrichment API",
    version="1.0.0",
)

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    request: Request,
    exc: RequestValidationError,
):
    errors = exc.errors()

    fields = []

    for error in errors:
        location = error.get("loc", [])

        if len(location) > 1:
            fields.append(str(location[-1]))

    return JSONResponse(
        status_code=400,
        content={
            "error": "Invalid request",
            "fields": fields,
        },
    )


class Category(str, Enum):
    FICTION = "fiction"
    NON_FICTION = "non-fiction"
    OTHER = "other"


class EnrichRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=1, max_length=500)
    description: str = Field(default="", max_length=2000)


class EnrichResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    category: Category
    summary: str
    confidence: float = Field(ge=0.0, le=1.0)
    quality_flags: list[str]


@app.post("/enrich", response_model=EnrichResponse)
def enrich(request: EnrichRequest):
    if os.getenv("LLM_STUB") == "1":
        return EnrichResponse(
            category=Category.OTHER,
            summary="Stub response for development.",
            confidence=0.0,
            quality_flags=["stub_mode"],
        )

    return EnrichResponse(
        category=Category.OTHER,
        summary="LLM integration will be added in Stage 2.",
        confidence=0.0,
        quality_flags=["not_implemented"],
    )