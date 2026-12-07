"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { Pencil, Trash2 } from "lucide-react";
import { deleteMovie, updateMovie } from "@/lib/api";
import { Movie, MovieUpdateInput } from "@/types/movie";
import { DeleteConfirmModal } from "@/components/DeleteConfirmModal";
import { MovieFormModal } from "@/components/MovieFormModal";

interface MovieDetailActionsProps {
  movie: Movie;
}

export function MovieDetailActions({ movie: initialMovie }: MovieDetailActionsProps) {
  const router = useRouter();
  const [movie, setMovie] = useState(initialMovie);
  const [editOpen, setEditOpen] = useState(false);
  const [deleteOpen, setDeleteOpen] = useState(false);

  const handleEdit = async (movieId: number, payload: MovieUpdateInput) => {
    const updated = await updateMovie(movieId, payload);
    setMovie(updated);
    router.refresh();
  };

  const handleDelete = async (movieId: number) => {
    await deleteMovie(movieId);
    router.push("/");
    router.refresh();
  };

  return (
    <>
      <div className="flex flex-wrap items-center gap-3">
        <button
          type="button"
          onClick={() => setEditOpen(true)}
          className="inline-flex items-center gap-2 rounded-xl border border-white/15 bg-white/5 px-4 py-2 text-sm font-semibold text-white transition-colors hover:bg-white/10"
        >
          <Pencil className="h-4 w-4" aria-hidden="true" />
          Edit Movie
        </button>
        <button
          type="button"
          onClick={() => setDeleteOpen(true)}
          className="inline-flex items-center gap-2 rounded-xl border border-rose-500/40 bg-rose-500/15 px-4 py-2 text-sm font-semibold text-rose-200 transition-colors hover:bg-rose-500/25"
        >
          <Trash2 className="h-4 w-4" aria-hidden="true" />
          Delete Movie
        </button>
      </div>

      <MovieFormModal
        isOpen={editOpen}
        mode="edit"
        initialMovie={movie}
        onClose={() => setEditOpen(false)}
        onSubmitCreate={async () => {}}
        onSubmitEdit={handleEdit}
      />

      <DeleteConfirmModal
        movie={deleteOpen ? movie : null}
        onClose={() => setDeleteOpen(false)}
        onConfirm={handleDelete}
      />
    </>
  );
}
