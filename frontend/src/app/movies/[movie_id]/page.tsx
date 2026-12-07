import Link from "next/link";
import { notFound } from "next/navigation";
import { ArrowLeft, Film } from "lucide-react";
import { getMovie } from "@/lib/api";
import { ApiClientError } from "@/types/movie";
import { Navbar } from "@/components/Navbar";
import { MovieDetailActions } from "@/components/MovieDetailActions";

export const dynamic = "force-dynamic";

interface MovieDetailPageProps {
  params: Promise<{ movie_id: string }>;
}

export default async function MovieDetailPage({ params }: MovieDetailPageProps) {
  const { movie_id } = await params;
  const parsedId = Number.parseInt(movie_id, 10);
  if (!Number.isFinite(parsedId) || parsedId <= 0 || String(parsedId) !== movie_id) {
    notFound();
  }

  let movie;
  try {
    movie = await getMovie(parsedId);
  } catch (err) {
    if (err instanceof ApiClientError && (err.status === 404 || err.status === 422)) {
      notFound();
    }
    throw err;
  }

  return (
    <div className="min-h-screen">
      <Navbar />
      <main className="mx-auto max-w-4xl px-4 py-10 sm:px-6 lg:px-8">
        <Link
          href="/"
          className="inline-flex items-center gap-2 text-sm font-medium text-zinc-400 transition-colors hover:text-amber-300"
        >
          <ArrowLeft className="h-4 w-4" aria-hidden="true" />
          Back to Catalog
        </Link>

        <article className="mt-6 rounded-3xl border border-white/10 bg-[#121620] p-6 sm:p-10 shadow-2xl">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <span className="inline-flex items-center gap-2 rounded-full border border-amber-400/25 bg-amber-400/10 px-3 py-1 text-xs font-semibold text-amber-300">
              <Film className="h-3.5 w-3.5" aria-hidden="true" />
              {movie.genre}
            </span>
            <span className="rounded-lg border border-white/10 bg-[#090b10] px-3 py-1 font-mono text-xs text-zinc-400">
              Movie ID: #{movie.movie_id}
            </span>
          </div>

          <h1 className="mt-5 text-3xl font-extrabold tracking-tight text-white sm:text-4xl">
            {movie.title}
          </h1>

          <div className="mt-6 border-t border-white/10 pt-6">
            <h2 className="text-xs font-semibold uppercase tracking-widest text-zinc-400">
              Synopsis
            </h2>
            <p className="mt-3 text-base leading-relaxed text-zinc-200">{movie.description}</p>
          </div>

          <div className="mt-8 border-t border-white/10 pt-6">
            <MovieDetailActions movie={movie} />
          </div>
        </article>
      </main>
    </div>
  );
}
