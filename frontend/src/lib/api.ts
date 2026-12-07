import {
  ApiClientError,
  Movie,
  MovieCreateInput,
  MovieQueryParams,
  MovieUpdateInput,
  PaginatedMovies,
} from "@/types/movie";

export function getApiBaseUrl(): string {
  return (process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000").replace(/\/+$/, "");
}

async function parseErrorResponse(res: Response): Promise<never> {
  let detail = `Request failed with status ${res.status}`;
  let code = "api_error";
  try {
    const body = await res.json();
    if (body && typeof body.detail === "string") {
      detail = body.detail;
    }
    if (body && typeof body.code === "string") {
      code = body.code;
    }
  } catch {
    // Keep fallback detail
  }
  throw new ApiClientError(detail, res.status, code);
}

export async function listMovies(params: MovieQueryParams = {}): Promise<PaginatedMovies> {
  const search = new URLSearchParams();
  if (params.q && params.q.trim()) search.set("q", params.q.trim());
  if (params.genre && params.genre.trim()) search.set("genre", params.genre.trim());
  if (params.sort_by) search.set("sort_by", params.sort_by);
  if (params.sort_order) search.set("sort_order", params.sort_order);
  if (params.page) search.set("page", String(params.page));
  if (params.page_size) search.set("page_size", String(params.page_size));

  const query = search.toString();
  const url = `${getApiBaseUrl()}/api/movies${query ? `?${query}` : ""}`;
  const res = await fetch(url, { cache: "no-store" });
  if (!res.ok) {
    return parseErrorResponse(res);
  }
  return res.json();
}

export async function getMovie(movieId: number): Promise<Movie> {
  const res = await fetch(`${getApiBaseUrl()}/api/movies/${movieId}`, {
    cache: "no-store",
  });
  if (!res.ok) {
    return parseErrorResponse(res);
  }
  return res.json();
}

export async function createMovie(payload: MovieCreateInput): Promise<Movie> {
  const res = await fetch(`${getApiBaseUrl()}/api/movies`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) {
    return parseErrorResponse(res);
  }
  return res.json();
}

export async function updateMovie(movieId: number, payload: MovieUpdateInput): Promise<Movie> {
  const res = await fetch(`${getApiBaseUrl()}/api/movies/${movieId}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) {
    return parseErrorResponse(res);
  }
  return res.json();
}

export async function deleteMovie(movieId: number): Promise<void> {
  const res = await fetch(`${getApiBaseUrl()}/api/movies/${movieId}`, {
    method: "DELETE",
  });
  if (!res.ok) {
    return parseErrorResponse(res);
  }
}
