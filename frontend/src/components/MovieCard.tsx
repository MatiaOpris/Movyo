"use client";

import Link from "next/link";
import { ArrowUpRight, Pencil, Trash2 } from "lucide-react";
import { Movie } from "@/types/movie";

interface MovieCardProps {
  movie: Movie;
  onEdit: (movie: Movie) => void;
  onDelete: (movie: Movie) => void;
}

export function MovieCard({ movie, onEdit, onDelete }: MovieCardProps) {
  const truncatedDescription =
    movie.description.length > 140
      ? `${movie.description.slice(0, 137)}...`
      : movie.description;

  return (
    <article className="group relative flex flex-col justify-between rounded-2xl border border-white/10 bg-[#121620]/90 p-5 shadow-lg transition-all duration-200 hover:-translate-y-0.5 hover:border-amber-400/40 hover:shadow-amber-500/10">
      <div>
        <div className="mb-3 flex items-start justify-between gap-3">
          <span className="inline-flex items-center rounded-full border border-amber-400/25 bg-amber-400/10 px-2.5 py-0.5 text-xs font-medium text-amber-300">
            {movie.genre}
          </span>
          <span className="text-xs font-mono text-zinc-500">#{movie.movie_id}</span>
        </div>

        <Link
          href={`/movies/${movie.movie_id}`}
          className="group/link inline-flex items-center gap-1.5 text-lg font-semibold text-white transition-colors hover:text-amber-300"
        >
          <span>{movie.title}</span>
          <ArrowUpRight
            className="h-4 w-4 opacity-0 transition-opacity group-hover/link:opacity-100"
            aria-hidden="true"
          />
        </Link>

        <p className="mt-2.5 text-sm leading-relaxed text-zinc-400">{truncatedDescription}</p>
      </div>

      <div className="mt-5 flex items-center justify-between border-t border-white/10 pt-4">
        <Link
          href={`/movies/${movie.movie_id}`}
          className="text-xs font-semibold uppercase tracking-wider text-amber-400 transition-colors hover:text-amber-300"
        >
          View Details
        </Link>

        <div className="flex items-center gap-1.5">
          <button
            type="button"
            onClick={() => onEdit(movie)}
            aria-label={`Edit ${movie.title}`}
            className="rounded-lg p-2 text-zinc-400 transition-colors hover:bg-white/10 hover:text-white focus:outline-none focus:ring-2 focus:ring-amber-400"
          >
            <Pencil className="h-4 w-4" aria-hidden="true" />
          </button>
          <button
            type="button"
            onClick={() => onDelete(movie)}
            aria-label={`Delete ${movie.title}`}
            className="rounded-lg p-2 text-zinc-400 transition-colors hover:bg-rose-500/15 hover:text-rose-400 focus:outline-none focus:ring-2 focus:ring-rose-500"
          >
            <Trash2 className="h-4 w-4" aria-hidden="true" />
          </button>
        </div>
      </div>
    </article>
  );
}
