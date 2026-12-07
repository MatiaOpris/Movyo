import { listMovies } from "@/lib/api";
import { MovieCatalogClient } from "@/components/MovieCatalogClient";
import { MovieQueryParams, PaginatedMovies } from "@/types/movie";

export const dynamic = "force-dynamic";

interface HomePageProps {
  searchParams: Promise<Record<string, string | string[] | undefined>>;
}

export default async function HomePage({ searchParams }: HomePageProps) {
  const resolved = await searchParams;
  const q = typeof resolved.q === "string" ? resolved.q : "";
  const genre = typeof resolved.genre === "string" ? resolved.genre : "";
  const sort_by =
    resolved.sort_by === "title" || resolved.sort_by === "genre"
      ? resolved.sort_by
      : "movie_id";
  const sort_order = resolved.sort_order === "desc" ? "desc" : "asc";
  const rawPage = typeof resolved.page === "string" ? Number.parseInt(resolved.page, 10) : 1;
  const page = Number.isFinite(rawPage) && rawPage > 0 ? rawPage : 1;

  const initialParams: MovieQueryParams = {
    q,
    genre,
    sort_by,
    sort_order,
    page,
    page_size: 12,
  };

  let initialData: PaginatedMovies = {
    items: [],
    total: 0,
    page,
    page_size: 12,
    total_pages: 1,
    genres: [],
  };
  let initialError: string | null = null;

  try {
    initialData = await listMovies(initialParams);
  } catch (err) {
    initialError =
      err instanceof Error
        ? `Unable to reach Movyo API: ${err.message}`
        : "Unable to load movie catalog.";
  }

  return (
    <MovieCatalogClient
      initialData={initialData}
      initialParams={initialParams}
      initialError={initialError}
    />
  );
}
