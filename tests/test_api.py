"""FastAPI endpoint, validation, and security tests for Movyo."""

import pytest
from fastapi.testclient import TestClient

from src.api.app import create_app
from src.api.security import SlidingWindowRateLimiter
from src.repository import ClientMemoryRepository, MovieMemoryRepository, RentalMemoryRepository
from src.services import MovieRentalService, UndoRedoService


def _make_client(max_requests: int = 120, enforce_origin: bool = False) -> TestClient:
    service = MovieRentalService(
        MovieMemoryRepository(),
        ClientMemoryRepository(),
        RentalMemoryRepository(),
        UndoRedoService(),
    )
    service.add_movie(1, "Inception", "A thief enters dreams to plant an idea.", "Sci-Fi")
    service.add_movie(2, "The Dark Knight", "Batman faces the Joker in Gotham.", "Action")
    service.add_movie(3, "Parasite", "Two families become entangled in Seoul.", "Thriller")

    limiter = SlidingWindowRateLimiter(max_requests=max_requests, window_seconds=60)
    app = create_app(
        movie_service=service,
        rate_limiter=limiter,
        enforce_origin_on_write=enforce_origin,
    )
    return TestClient(app)


def test_list_search_filter_sort_and_pagination():
    with _make_client() as client:
        res = client.get("/api/movies?page=1&page_size=2&sort_by=title&sort_order=asc")
        assert res.status_code == 200
        body = res.json()
        assert body["total"] == 3
        assert body["total_pages"] == 2
        assert [m["title"] for m in body["items"]] == ["Inception", "Parasite"]
        assert "Sci-Fi" in body["genres"]

        # Case-insensitive partial search
        search_res = client.get("/api/movies?q=gotham")
        assert search_res.status_code == 200
        assert len(search_res.json()["items"]) == 1
        assert search_res.json()["items"][0]["movie_id"] == 2

        # Genre filter
        genre_res = client.get("/api/movies?genre=thriller")
        assert genre_res.status_code == 200
        assert genre_res.json()["total"] == 1


def test_crud_lifecycle_and_errors():
    with _make_client() as client:
        # Create (auto ID)
        create_res = client.post(
            "/api/movies",
            json={"title": "Whiplash", "description": "A young drummer.", "genre": "Drama"},
        )
        assert create_res.status_code == 201
        created = create_res.json()
        assert created["movie_id"] == 4

        # Get
        get_res = client.get("/api/movies/4")
        assert get_res.status_code == 200
        assert get_res.json()["title"] == "Whiplash"

        # Patch
        patch_res = client.patch("/api/movies/4", json={"genre": "Drama, Music"})
        assert patch_res.status_code == 200
        assert patch_res.json()["genre"] == "Drama, Music"

        # Delete
        del_res = client.delete("/api/movies/4")
        assert del_res.status_code == 204

        # Missing after delete
        missing_res = client.get("/api/movies/4")
        assert missing_res.status_code == 404
        assert missing_res.json()["code"] == "not_found"

        # Duplicate ID
        dup_res = client.post(
            "/api/movies",
            json={"movie_id": 1, "title": "Dup", "description": "Dup", "genre": "Drama"},
        )
        assert dup_res.status_code == 400
        assert dup_res.json()["code"] == "duplicate_id"


def test_validation_malformed_json_and_invalid_ids():
    with _make_client() as client:
        assert client.get("/api/movies/0").status_code == 422
        assert client.get("/api/movies/abc").status_code == 422
        assert client.post("/api/movies", json={"title": "   ", "description": "x", "genre": "y"}).status_code == 422
        assert client.post("/api/movies", json={"title": "A", "description": "B", "genre": "C", "extra": 1}).status_code == 422
        assert client.patch("/api/movies/1", json={}).status_code == 422

        malformed = client.post(
            "/api/movies",
            content="{not valid json",
            headers={"Content-Type": "application/json"},
        )
        assert malformed.status_code == 422


def test_security_cors_origin_content_type_body_limit_and_rate_limit():
    with _make_client(max_requests=5, enforce_origin=True) as client:
        # Allowed origin (including Next.js fallback port 3004) succeeds
        ok_res = client.post(
            "/api/movies",
            json={"title": "Matrix", "description": "Simulation", "genre": "Sci-Fi"},
            headers={"Origin": "http://localhost:3004"},
        )
        assert ok_res.status_code == 201
        assert ok_res.headers.get("access-control-allow-origin") == "http://localhost:3004"
        assert ok_res.headers.get("x-content-type-options") == "nosniff"
        assert ok_res.headers.get("x-frame-options") == "DENY"

        # Disallowed origin blocked with 403
        bad_origin = client.post(
            "/api/movies",
            json={"title": "Bad", "description": "Bad", "genre": "Bad"},
            headers={"Origin": "https://evil.example"},
        )
        assert bad_origin.status_code == 403

        # Missing origin when enforce_origin_on_write=True blocked with 403
        no_origin = client.delete("/api/movies/1")
        assert no_origin.status_code == 403

        # Wrong Content-Type rejected
        wrong_ct = client.post(
            "/api/movies",
            content="title=Test",
            headers={"Origin": "http://localhost:3000", "Content-Type": "text/plain"},
        )
        assert wrong_ct.status_code == 400
        assert wrong_ct.json()["code"] == "invalid_content_type"

        # Rate limit triggered on 6th request
        client.get("/api/movies")
        rate_limited = client.get("/api/movies")
        assert rate_limited.status_code == 429
        assert "retry-after" in rate_limited.headers


def test_security_oversized_body_xss_and_nosql_payloads():
    with _make_client() as client:
        # Oversized body (>64KB)
        huge_desc = "x" * 70_000
        oversized = client.post(
            "/api/movies",
            json={"title": "Huge", "description": huge_desc, "genre": "Drama"},
        )
        assert oversized.status_code == 400
        assert oversized.json()["code"] == "payload_too_large"

        # XSS payload stored as plain text without execution
        xss_title = "<script>alert('xss')</script>"
        xss_res = client.post(
            "/api/movies",
            json={"title": xss_title, "description": "<img src=x onerror=alert(1)>", "genre": "Horror"},
        )
        assert xss_res.status_code == 201
        assert xss_res.json()["title"] == xss_title

        # NoSQL injection-like query string treated as literal search text
        nosql_res = client.get('/api/movies?q={"$ne":""}&genre=$where')
        assert nosql_res.status_code == 200
        assert nosql_res.json()["total"] == 0


def test_mongo_fallback_behavior(monkeypatch):
    from src.api.dependencies import AppContainer
    from src.domain.exceptions import RepositoryError
    from src.repository.mongo_repository import MovieMongoRepository

    def _fail_from_uri(*_args, **_kwargs):
        raise RepositoryError("Simulated connection refused")

    monkeypatch.setattr(MovieMongoRepository, "from_uri", staticmethod(_fail_from_uri))
    monkeypatch.setenv("MONGODB_URI", "mongodb://localhost:27017")
    monkeypatch.setenv("MOVYO_ALLOW_MEMORY_FALLBACK", "true")

    c = AppContainer()
    service = c.initialize()
    assert c.backend_name == "inmemory"
    assert len(service.get_movies()) == 10

    monkeypatch.setenv("MOVYO_ALLOW_MEMORY_FALLBACK", "false")
    c2 = AppContainer()
    with pytest.raises(RepositoryError):
        c2.initialize()
