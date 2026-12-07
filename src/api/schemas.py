"""Pydantic request and response schemas for the Movyo REST API."""

from typing import List, Optional
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


def _clean_text(value: str, field_name: str) -> str:
    if "\x00" in value:
        raise ValueError(f"{field_name} contains invalid null bytes.")
    cleaned = value.strip()
    if not cleaned:
        raise ValueError(f"{field_name} cannot be empty or whitespace.")
    return cleaned


class MovieCreate(BaseModel):
    """Payload for creating a new movie."""

    model_config = ConfigDict(extra="forbid")

    movie_id: Optional[int] = Field(
        default=None,
        gt=0,
        le=2_147_483_647,
        description="Optional positive integer ID. Auto-generated if omitted.",
    )
    title: str = Field(..., min_length=1, max_length=200, description="Movie title.")
    description: str = Field(..., min_length=1, max_length=2000, description="Movie synopsis.")
    genre: str = Field(..., min_length=1, max_length=120, description="Movie genre(s).")

    @field_validator("title", "description", "genre")
    @classmethod
    def validate_non_empty_text(cls, value: str, info) -> str:
        return _clean_text(value, info.field_name)


class MovieUpdate(BaseModel):
    """Payload for partially updating an existing movie."""

    model_config = ConfigDict(extra="forbid")

    title: Optional[str] = Field(default=None, min_length=1, max_length=200)
    description: Optional[str] = Field(default=None, min_length=1, max_length=2000)
    genre: Optional[str] = Field(default=None, min_length=1, max_length=120)

    @field_validator("title", "description", "genre")
    @classmethod
    def validate_optional_text(cls, value: Optional[str], info) -> Optional[str]:
        if value is None:
            return None
        return _clean_text(value, info.field_name)

    @model_validator(mode="after")
    def validate_at_least_one_field(self) -> "MovieUpdate":
        if self.title is None and self.description is None and self.genre is None:
            raise ValueError("At least one field (title, description, or genre) must be provided.")
        return self


class MovieResponse(BaseModel):
    """Public movie representation returned by the API."""

    movie_id: int
    title: str
    description: str
    genre: str


class PaginatedMoviesResponse(BaseModel):
    """Paginated movie catalog response."""

    items: List[MovieResponse]
    total: int
    page: int
    page_size: int
    total_pages: int
    genres: List[str]


class ErrorResponse(BaseModel):
    """Consistent error payload returned by all error handlers."""

    detail: str
    code: str
