export interface Movie {
  movie_id: number;
  title: string;
  description: string;
  genre: string;
}

export interface PaginatedMovies {
  items: Movie[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
  genres: string[];
}

export interface MovieCreateInput {
  title: string;
  description: string;
  genre: string;
  movie_id?: number;
}

export interface MovieUpdateInput {
  title?: string;
  description?: string;
  genre?: string;
}

export interface MovieQueryParams {
  q?: string;
  genre?: string;
  sort_by?: "movie_id" | "title" | "genre";
  sort_order?: "asc" | "desc";
  page?: number;
  page_size?: number;
}

export class ApiClientError extends Error {
  status: number;
  code: string;

  constructor(message: string, status: number, code = "api_error") {
    super(message);
    this.name = "ApiClientError";
    this.status = status;
    this.code = code;
  }
}
