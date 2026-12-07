"""REST API endpoints for the Movyo movie catalog."""

import math
from typing import Literal, Optional

from fastapi import APIRouter, Depends, Path, Query, status

from src.api.dependencies import get_movie_service
from src.api.schemas import (
    ErrorResponse,
    MovieCreate,
    MovieResponse,
    MovieUpdate,
    PaginatedMoviesResponse,
)
from src.services.movie_rental_service import MovieRentalService

router = APIRouter(prefix="/api/movies", tags=["Movies"])


@router.get(
    "",
    response_model=PaginatedMoviesResponse,
    summary="List paginated movies",
    description="Retrieve movies with optional search, genre filtering, sorting, and pagination.",
    responses={422: {"model": ErrorResponse}, 429: {"model": ErrorResponse}},
)
def list_movies(
    q: Optional[str] = Query(default=None, max_length=120, description="Case-insensitive partial search across ID, title, description, or genre."),
    genre: Optional[str] = Query(default=None, max_length=80, description="Filter by genre substring."),
    sort_by: Literal["movie_id", "title", "genre"] = Query(default="movie_id"),
    sort_order: Literal["asc", "desc"] = Query(default="asc"),
    page: int = Query(default=1, ge=1, le=10_000),
    page_size: int = Query(default=12, ge=1, le=50),
    service: MovieRentalService = Depends(get_movie_service),
) -> PaginatedMoviesResponse:
    items, total, genres = service.list_movies_paginated(
        q=q,
        genre=genre,
        sort_by=sort_by,
        sort_order=sort_order,
        page=page,
        page_size=page_size,
    )
    total_pages = max(1, math.ceil(total / page_size)) if total > 0 else 1
    return PaginatedMoviesResponse(
        items=[MovieResponse(**m.to_dict()) for m in items],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
        genres=genres,
    )


@router.get(
    "/{movie_id}",
    response_model=MovieResponse,
    summary="Get a movie by ID",
    responses={404: {"model": ErrorResponse}, 422: {"model": ErrorResponse}},
)
def get_movie(
    movie_id: int = Path(..., gt=0, le=2_147_483_647),
    service: MovieRentalService = Depends(get_movie_service),
) -> MovieResponse:
    movie = service.get_movie(movie_id)
    return MovieResponse(**movie.to_dict())


@router.post(
    "",
    response_model=MovieResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new movie",
    responses={400: {"model": ErrorResponse}, 422: {"model": ErrorResponse}, 429: {"model": ErrorResponse}},
)
def create_movie(
    payload: MovieCreate,
    service: MovieRentalService = Depends(get_movie_service),
) -> MovieResponse:
    movie_id = payload.movie_id if payload.movie_id is not None else service.get_next_movie_id()
    movie = service.add_movie(
        movie_id=movie_id,
        title=payload.title,
        description=payload.description,
        genre=payload.genre,
    )
    return MovieResponse(**movie.to_dict())


@router.patch(
    "/{movie_id}",
    response_model=MovieResponse,
    summary="Update an existing movie",
    responses={400: {"model": ErrorResponse}, 404: {"model": ErrorResponse}, 422: {"model": ErrorResponse}},
)
def update_movie(
    payload: MovieUpdate,
    movie_id: int = Path(..., gt=0, le=2_147_483_647),
    service: MovieRentalService = Depends(get_movie_service),
) -> MovieResponse:
    existing = service.get_movie(movie_id)
    updated = service.update_movie(
        movie_id=movie_id,
        title=payload.title if payload.title is not None else existing.title,
        description=payload.description if payload.description is not None else existing.description,
        genre=payload.genre if payload.genre is not None else existing.genre,
    )
    return MovieResponse(**updated.to_dict())


@router.delete(
    "/{movie_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a movie",
    responses={404: {"model": ErrorResponse}, 422: {"model": ErrorResponse}},
)
def delete_movie(
    movie_id: int = Path(..., gt=0, le=2_147_483_647),
    service: MovieRentalService = Depends(get_movie_service),
) -> None:
    service.remove_movie(movie_id)
