import os
import logging
import time
import uuid

from src.logging_config import configure_logging

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field

from src.llm.schema import Category, EnrichResponse
from src.llm.service import EnrichmentError, enrich_with_validation


configure_logging()

logger = logging.getLogger(__name__)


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


class EnrichRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=1, max_length=500)
    description: str = Field(default="", max_length=2000)


@app.post("/enrich", response_model=EnrichResponse)
def enrich(request: EnrichRequest):
    request_id = str(uuid.uuid4())
    start_time = time.perf_counter()

    logger.info(
        "enrichment_started",
        extra={
            "extra_fields": {
                "request_id": request_id,
                "model": os.getenv("LLM_MODEL", "unknown"),
                "provider": os.getenv("LLM_BASE_URL", "unknown"),
            }
        },
    )

    if os.getenv("LLM_STUB") == "1":
        result = EnrichResponse(
            category=Category.OTHER,
            summary="Stub response for development.",
            confidence=0.0,
            quality_flags=["stub_mode"],
        )

        logger.info(
            "enrichment_completed",
            extra={
                "extra_fields": {
                    "request_id": request_id,
                    "latency_ms": round(
                        (time.perf_counter() - start_time) * 1000,
                        2,
                    ),
                    "retry_count": 0,
                }
            },
        )

        return result

    try:
        result,retry_count  = enrich_with_validation(
            request.title,
            request.description,
        )

        logger.info(
            "enrichment_completed",
            extra={
                "extra_fields": {
                    "request_id": request_id,
                    "latency_ms": round(
                        (time.perf_counter() - start_time) * 1000,
                        2,
                    ),
                    "retry_count": retry_count,
                }
            },
        )

        return result

    except EnrichmentError:
        logger.error(
            "enrichment_failed",
            extra={
                "extra_fields": {
                    "request_id": request_id,
                    "latency_ms": round(
                        (time.perf_counter() - start_time) * 1000,
                        2,
                    ),
                    "error_type": "EnrichmentError",
                }
            },
        )

        raise HTTPException(
            status_code=502,
            detail=(
                "LLM response could not be validated "
                "after one repair attempt."
            ),
        )