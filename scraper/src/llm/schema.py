from enum import Enum

from pydantic import BaseModel, ConfigDict, Field


class Category(str, Enum):
    FICTION = "fiction"
    NON_FICTION = "non-fiction"
    OTHER = "other"


class EnrichResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    category: Category
    summary: str = Field(min_length=1)
    confidence: float = Field(ge=0.0, le=1.0)
    quality_flags: list[str]