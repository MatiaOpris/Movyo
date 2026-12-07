"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { ChevronLeft, ChevronRight, Film, Loader2, Search, SlidersHorizontal, X } from "lucide-react";
import { createMovie, deleteMovie, listMovies, updateMovie } from "@/lib/api";
import {
  Movie,
  MovieCreateInput,
  MovieQueryParams,
  MovieUpdateInput,
  PaginatedMovies,
} from "@/types/movie";
import { DeleteConfirmModal } from "@/components/DeleteConfirmModal";
import { MovieCard } from "@/components/MovieCard";
import { MovieFormModal } from "@/components/MovieFormModal";
import { Navbar } from "@/components/Navbar";

interface MovieCatalogClientProps {
  initialData: PaginatedMovies;
  initialParams: MovieQueryParams;
  initialError?: string | null;
}

export function MovieCatalogClient({
  initialData,
  initialParams,
  initialError = null,
}: MovieCatalogClientProps) {
  const [data, setData] = useState<PaginatedMovies>(initialData);
  const [searchInput, setSearchInput] = useState(initialParams.q || "");
  const [debouncedQuery, setDebouncedQuery] = useState(initialParams.q || "");
  const [genre, setGenre] = useState(initialParams.genre || "");
  const [sortBy, setSortBy] = useState<"movie_id" | "title" | "genre">(
    initialParams.sort_by || "movie_id"
  );
  const [sortOrder, setSortOrder] = useState<"asc" | "desc">(initialParams.sort_order || "asc");
  const [page, setPage] = useState(initialParams.page || 1);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(initialError);
  const [banner, setBanner] = useState<string | null>(null);

  const [formModalOpen, setFormModalOpen] = useState(false);
  const [formMode, setFormMode] = useState<"create" | "edit">("create");
  const [editingMovie, setEditingMovie] = useState<Movie | null>(null);
  const [deletingMovie, setDeletingMovie] = useState<Movie | null>(null);

  const isFirstRender = useRef(true);

  useEffect(() => {
    if (searchInput === debouncedQuery) return;
    const timer = setTimeout(() => {
      setDebouncedQuery(searchInput);
      setPage(1);
    }, 300);
    return () => clearTimeout(timer);
  }, [searchInput, debouncedQuery]);

  const syncUrlParams = useCallback(
    (qVal: string, genreVal: string, sortField: string, order: string, pageNum: number) => {
      if (typeof window === "undefined") return;
      const params = new URLSearchParams();
      if (qVal.trim()) params.set("q", qVal.trim());
      if (genreVal.trim()) params.set("genre", genreVal.trim());
      if (sortField !== "movie_id") params.set("sort_by", sortField);
      if (order !== "asc") params.set("sort_order", order);
      if (pageNum > 1) params.set("page", String(pageNum));
      const qs = params.toString();
      window.history.replaceState(null, "", qs ? `/?${qs}` : "/");
    },
    []
  );

  const fetchCatalog = useCallback(async () => {
    setIsLoading(true);
    setError(null);
    try {
      const result = await listMovies({
        q: debouncedQuery,
        genre,
        sort_by: sortBy,
        sort_order: sortOrder,
        page,
        page_size: 12,
      });
      setData(result);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load movies.");
    } finally {
      setIsLoading(false);
    }
  }, [debouncedQuery, genre, sortBy, sortOrder, page]);

  useEffect(() => {
    if (isFirstRender.current) {
      isFirstRender.current = false;
      return;
    }
    syncUrlParams(debouncedQuery, genre, sortBy, sortOrder, page);
    fetchCatalog();
  }, [debouncedQuery, genre, sortBy, sortOrder, page, syncUrlParams, fetchCatalog]);

  const handleCreateMovie = async (payload: MovieCreateInput) => {
    const created = await createMovie(payload);
    setBanner(`Added "${created.title}" to the catalog.`);
    await fetchCatalog();
  };

  const handleEditMovie = async (movieId: number, payload: MovieUpdateInput) => {
    const updated = await updateMovie(movieId, payload);
    setBanner(`Updated "${updated.title}".`);
    await fetchCatalog();
  };

  const handleDeleteMovie = async (movieId: number) => {
    await deleteMovie(movieId);
    setBanner("Movie deleted permanently.");
    await fetchCatalog();
  };

  const clearFilters = () => {
    setSearchInput("");
    setDebouncedQuery("");
    setGenre("");
    setSortBy("movie_id");
    setSortOrder("asc");
    setPage(1);
  };

  return (
    <div className="min-h-screen">
      <Navbar
        onAddClick={() => {
          setFormMode("create");
          setEditingMovie(null);
          setFormModalOpen(true);
        }}
      />

      <main className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
        <section className="mb-8 rounded-3xl border border-white/10 bg-gradient-to-br from-[#161b29] via-[#121620] to-[#0c0f17] p-6 sm:p-8 shadow-2xl">
          <div className="max-w-2xl">
            <p className="text-xs font-semibold uppercase tracking-widest text-amber-400">
              Public Movie Discovery
            </p>
            <h1 className="mt-2 text-3xl font-extrabold tracking-tight text-white sm:text-4xl">
              Explore &amp; Curate the Movyo Catalog
            </h1>
            <p className="mt-2 text-sm text-zinc-400 sm:text-base">
              Search across titles, genres, synopses, and movie IDs — or contribute new entries in
              real time.
            </p>
          </div>

          <div className="mt-6 grid grid-cols-1 gap-3 md:grid-cols-12">
            <div className="relative md:col-span-5">
              <Search
                className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-zinc-500"
                aria-hidden="true"
              />
              <input
                type="search"
                value={searchInput}
                onChange={(e) => setSearchInput(e.target.value)}
                placeholder="Search by title, genre, description, or ID..."
                aria-label="Search movies"
                className="w-full rounded-xl border border-white/15 bg-[#090b10] py-2.5 pl-10 pr-4 text-sm text-white placeholder-zinc-500 focus:border-amber-400 focus:outline-none focus:ring-1 focus:ring-amber-400"
              />
            </div>

            <div className="md:col-span-3">
              <select
                value={genre}
                onChange={(e) => {
                  setGenre(e.target.value);
                  setPage(1);
                }}
                aria-label="Filter by genre"
                className="w-full rounded-xl border border-white/15 bg-[#090b10] px-3.5 py-2.5 text-sm text-white focus:border-amber-400 focus:outline-none focus:ring-1 focus:ring-amber-400"
              >
                <option value="">All Genres</option>
                {data.genres.map((g) => (
                  <option key={g} value={g}>
                    {g}
                  </option>
                ))}
              </select>
            </div>

            <div className="flex gap-2 md:col-span-4">
              <div className="relative flex-1">
                <SlidersHorizontal
                  className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-zinc-500"
                  aria-hidden="true"
                />
                <select
                  value={`${sortBy}:${sortOrder}`}
                  onChange={(e) => {
                    const [field, ord] = e.target.value.split(":") as [
                      "movie_id" | "title" | "genre",
                      "asc" | "desc"
                    ];
                    setSortBy(field);
                    setSortOrder(ord);
                    setPage(1);
                  }}
                  aria-label="Sort movies"
                  className="w-full rounded-xl border border-white/15 bg-[#090b10] py-2.5 pl-9 pr-3 text-sm text-white focus:border-amber-400 focus:outline-none focus:ring-1 focus:ring-amber-400"
                >
                  <option value="movie_id:asc">ID (Lowest first)</option>
                  <option value="movie_id:desc">ID (Highest first)</option>
                  <option value="title:asc">Title (A–Z)</option>
                  <option value="title:desc">Title (Z–A)</option>
                  <option value="genre:asc">Genre (A–Z)</option>
                  <option value="genre:desc">Genre (Z–A)</option>
                </select>
              </div>

              {(searchInput || genre || sortBy !== "movie_id" || sortOrder !== "asc") && (
                <button
                  type="button"
                  onClick={clearFilters}
                  className="inline-flex items-center gap-1 rounded-xl border border-white/15 px-3 py-2 text-xs font-medium text-zinc-300 transition-colors hover:bg-white/10"
                >
                  <X className="h-3.5 w-3.5" aria-hidden="true" />
                  Reset
                </button>
              )}
            </div>
          </div>
        </section>

        {banner && (
          <div
            role="status"
            className="mb-6 flex items-center justify-between rounded-xl border border-emerald-500/30 bg-emerald-500/10 px-4 py-3 text-sm text-emerald-200"
          >
            <span>{banner}</span>
            <button
              type="button"
              onClick={() => setBanner(null)}
              aria-label="Dismiss notification"
              className="text-emerald-300 hover:text-white"
            >
              <X className="h-4 w-4" />
            </button>
          </div>
        )}

        {error && (
          <div
            role="alert"
            className="mb-6 flex items-center justify-between rounded-xl border border-rose-500/40 bg-rose-500/10 px-4 py-3 text-sm text-rose-200"
          >
            <span>{error}</span>
            <button
              type="button"
              onClick={fetchCatalog}
              className="rounded-lg border border-rose-400/40 px-3 py-1 text-xs font-semibold hover:bg-rose-500/20"
            >
              Retry
            </button>
          </div>
        )}

        <div className="mb-4 flex items-center justify-between text-sm text-zinc-400">
          <span>
            Showing <strong className="text-white">{data.items.length}</strong> of{" "}
            <strong className="text-white">{data.total}</strong> movies
          </span>
          {isLoading && (
            <span className="inline-flex items-center gap-1.5 text-amber-300">
              <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
              Updating...
            </span>
          )}
        </div>

        {data.items.length === 0 && !isLoading ? (
          <div className="flex flex-col items-center justify-center rounded-2xl border border-dashed border-white/15 bg-[#121620]/60 py-16 text-center">
            <Film className="h-10 w-10 text-zinc-500" aria-hidden="true" />
            <h2 className="mt-4 text-lg font-semibold text-white">No movies found</h2>
            <p className="mt-1 max-w-sm text-sm text-zinc-400">
              Try adjusting your search query or genre filter, or add a new movie to the catalog.
            </p>
            <button
              type="button"
              onClick={() => {
                setFormMode("create");
                setEditingMovie(null);
                setFormModalOpen(true);
              }}
              className="mt-5 rounded-xl bg-amber-400 px-4 py-2 text-sm font-semibold text-slate-950 hover:bg-amber-300"
            >
              Add a Movie
            </button>
          </div>
        ) : (
          <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-3">
            {data.items.map((movie) => (
              <MovieCard
                key={movie.movie_id}
                movie={movie}
                onEdit={(m) => {
                  setFormMode("edit");
                  setEditingMovie(m);
                  setFormModalOpen(true);
                }}
                onDelete={(m) => setDeletingMovie(m)}
              />
            ))}
          </div>
        )}

        {data.total_pages > 1 && (
          <nav
            aria-label="Pagination"
            className="mt-8 flex items-center justify-center gap-3"
          >
            <button
              type="button"
              onClick={() => setPage((p) => Math.max(1, p - 1))}
              disabled={page <= 1 || isLoading}
              className="inline-flex items-center gap-1 rounded-xl border border-white/15 bg-[#121620] px-3.5 py-2 text-sm font-medium text-zinc-200 transition-colors hover:bg-white/10 disabled:cursor-not-allowed disabled:opacity-40"
            >
              <ChevronLeft className="h-4 w-4" aria-hidden="true" />
              Previous
            </button>
            <span className="text-sm text-zinc-400">
              Page <strong className="text-white">{data.page}</strong> of{" "}
              <strong className="text-white">{data.total_pages}</strong>
            </span>
            <button
              type="button"
              onClick={() => setPage((p) => Math.min(data.total_pages, p + 1))}
              disabled={page >= data.total_pages || isLoading}
              className="inline-flex items-center gap-1 rounded-xl border border-white/15 bg-[#121620] px-3.5 py-2 text-sm font-medium text-zinc-200 transition-colors hover:bg-white/10 disabled:cursor-not-allowed disabled:opacity-40"
            >
              Next
              <ChevronRight className="h-4 w-4" aria-hidden="true" />
            </button>
          </nav>
        )}
      </main>

      <MovieFormModal
        isOpen={formModalOpen}
        mode={formMode}
        initialMovie={editingMovie}
        onClose={() => setFormModalOpen(false)}
        onSubmitCreate={handleCreateMovie}
        onSubmitEdit={handleEditMovie}
      />

      <DeleteConfirmModal
        movie={deletingMovie}
        onClose={() => setDeletingMovie(null)}
        onConfirm={handleDeleteMovie}
      />
    </div>
  );
}
