import os

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field

from src.llm.schema import Category, EnrichResponse
from src.llm.service import EnrichmentError, enrich_with_validation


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
    if os.getenv("LLM_STUB") == "1":
        return EnrichResponse(
            category=Category.OTHER,
            summary="Stub response for development.",
            confidence=0.0,
            quality_flags=["stub_mode"],
        )

    try:
        return enrich_with_validation(
            request.title,
            request.description,
        )
    except EnrichmentError:
        raise HTTPException(
            status_code=502,
            detail=(
                "LLM response could not be validated "
                "after one repair attempt."
            ),
        )