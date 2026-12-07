"use client";

import { useEffect, useState } from "react";
import { Loader2, X } from "lucide-react";
import { ApiClientError, Movie, MovieCreateInput, MovieUpdateInput } from "@/types/movie";

interface MovieFormModalProps {
  isOpen: boolean;
  mode: "create" | "edit";
  initialMovie?: Movie | null;
  onClose: () => void;
  onSubmitCreate: (payload: MovieCreateInput) => Promise<void>;
  onSubmitEdit: (movieId: number, payload: MovieUpdateInput) => Promise<void>;
}

export function MovieFormModal({
  isOpen,
  mode,
  initialMovie,
  onClose,
  onSubmitCreate,
  onSubmitEdit,
}: MovieFormModalProps) {
  const [title, setTitle] = useState("");
  const [genre, setGenre] = useState("");
  const [description, setDescription] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  useEffect(() => {
    if (!isOpen) return;
    if (mode === "edit" && initialMovie) {
      setTitle(initialMovie.title);
      setGenre(initialMovie.genre);
      setDescription(initialMovie.description);
    } else {
      setTitle("");
      setGenre("");
      setDescription("");
    }
    setError(null);
    setIsSubmitting(false);
  }, [isOpen, mode, initialMovie]);

  if (!isOpen) return null;

  const validateClient = (): string | null => {
    if (!title.trim()) return "Title is required.";
    if (title.trim().length > 200) return "Title must be at most 200 characters.";
    if (!genre.trim()) return "Genre is required.";
    if (genre.trim().length > 120) return "Genre must be at most 120 characters.";
    if (!description.trim()) return "Description is required.";
    if (description.trim().length > 2000) return "Description must be at most 2000 characters.";
    return null;
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (isSubmitting) return;

    const validationError = validateClient();
    if (validationError) {
      setError(validationError);
      return;
    }

    setError(null);
    setIsSubmitting(true);
    try {
      const payload = {
        title: title.trim(),
        genre: genre.trim(),
        description: description.trim(),
      };
      if (mode === "create") {
        await onSubmitCreate(payload);
      } else if (initialMovie) {
        await onSubmitEdit(initialMovie.movie_id, payload);
      }
      onClose();
    } catch (err) {
      if (err instanceof ApiClientError) {
        setError(err.message);
      } else if (err instanceof Error) {
        setError(err.message);
      } else {
        setError("Failed to save movie. Please try again.");
      }
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4 backdrop-blur-sm"
      role="dialog"
      aria-modal="true"
      aria-labelledby="movie-form-title"
    >
      <div className="w-full max-w-lg rounded-2xl border border-white/15 bg-[#121620] p-6 shadow-2xl">
        <div className="mb-5 flex items-center justify-between">
          <h2 id="movie-form-title" className="text-xl font-bold text-white">
            {mode === "create" ? "Add New Movie" : `Edit "${initialMovie?.title}"`}
          </h2>
          <button
            type="button"
            onClick={onClose}
            disabled={isSubmitting}
            aria-label="Close modal"
            className="rounded-lg p-1.5 text-zinc-400 transition-colors hover:bg-white/10 hover:text-white"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <form onSubmit={handleSubmit} noValidate className="space-y-4">
          {error && (
            <div
              role="alert"
              className="rounded-xl border border-rose-500/40 bg-rose-500/10 px-4 py-3 text-sm text-rose-200"
            >
              {error}
            </div>
          )}

          <div>
            <label htmlFor="movie-title" className="mb-1.5 block text-sm font-medium text-zinc-300">
              Title
            </label>
            <input
              id="movie-title"
              type="text"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              maxLength={200}
              required
              placeholder="e.g. Interstellar"
              className="w-full rounded-xl border border-white/15 bg-[#090b10] px-3.5 py-2.5 text-sm text-white placeholder-zinc-500 focus:border-amber-400 focus:outline-none focus:ring-1 focus:ring-amber-400"
            />
          </div>

          <div>
            <label htmlFor="movie-genre" className="mb-1.5 block text-sm font-medium text-zinc-300">
              Genre
            </label>
            <input
              id="movie-genre"
              type="text"
              value={genre}
              onChange={(e) => setGenre(e.target.value)}
              maxLength={120}
              required
              placeholder="e.g. Sci-Fi, Drama"
              className="w-full rounded-xl border border-white/15 bg-[#090b10] px-3.5 py-2.5 text-sm text-white placeholder-zinc-500 focus:border-amber-400 focus:outline-none focus:ring-1 focus:ring-amber-400"
            />
          </div>

          <div>
            <label
              htmlFor="movie-description"
              className="mb-1.5 block text-sm font-medium text-zinc-300"
            >
              Description
            </label>
            <textarea
              id="movie-description"
              rows={4}
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              maxLength={2000}
              required
              placeholder="Write a concise synopsis..."
              className="w-full rounded-xl border border-white/15 bg-[#090b10] px-3.5 py-2.5 text-sm text-white placeholder-zinc-500 focus:border-amber-400 focus:outline-none focus:ring-1 focus:ring-amber-400"
            />
          </div>

          <div className="flex items-center justify-end gap-3 pt-2">
            <button
              type="button"
              onClick={onClose}
              disabled={isSubmitting}
              className="rounded-xl border border-white/15 px-4 py-2 text-sm font-medium text-zinc-300 transition-colors hover:bg-white/5"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={isSubmitting}
              className="inline-flex items-center gap-2 rounded-xl bg-amber-400 px-5 py-2 text-sm font-semibold text-slate-950 transition-all hover:bg-amber-300 disabled:cursor-not-allowed disabled:opacity-60"
            >
              {isSubmitting && <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />}
              {mode === "create" ? "Create Movie" : "Save Changes"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
