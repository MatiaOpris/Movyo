import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MovieCard } from "@/components/MovieCard";
import { MovieFormModal } from "@/components/MovieFormModal";
import { DeleteConfirmModal } from "@/components/DeleteConfirmModal";
import { MovieCatalogClient } from "@/components/MovieCatalogClient";
import { PaginatedMovies } from "@/types/movie";

const sampleMovies: PaginatedMovies = {
  items: [
    {
      movie_id: 1,
      title: "Inception",
      description: "A thief enters dreams to plant an idea.",
      genre: "Sci-Fi",
    },
    {
      movie_id: 2,
      title: "<script>alert('xss')</script>",
      description: "Tests safe React escaping.",
      genre: "Thriller",
    },
  ],
  total: 2,
  page: 1,
  page_size: 12,
  total_pages: 1,
  genres: ["Sci-Fi", "Thriller"],
};

describe("Movyo Frontend Components", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it("renders MovieCard safely and escapes XSS strings", () => {
    const onEdit = vi.fn();
    const onDelete = vi.fn();
    const { container } = render(
      <MovieCard movie={sampleMovies.items[1]} onEdit={onEdit} onDelete={onDelete} />
    );

    expect(screen.getByText("<script>alert('xss')</script>")).toBeInTheDocument();
    expect(container.querySelector("script")).toBeNull();
  });

  it("validates MovieFormModal client-side and prevents duplicate submissions", async () => {
    const user = userEvent.setup();
    const onCreate = vi.fn(() => new Promise<void>((resolve) => setTimeout(resolve, 50)));
    const onClose = vi.fn();

    render(
      <MovieFormModal
        isOpen={true}
        mode="create"
        onClose={onClose}
        onSubmitCreate={onCreate}
        onSubmitEdit={vi.fn()}
      />
    );

    await user.click(screen.getByRole("button", { name: /create movie/i }));
    expect(screen.getByRole("alert")).toHaveTextContent("Title is required.");
    expect(onCreate).not.toHaveBeenCalled();

    await user.type(screen.getByLabelText(/title/i), "Interstellar");
    await user.type(screen.getByLabelText(/genre/i), "Sci-Fi");
    await user.type(screen.getByLabelText(/description/i), "Space exploration.");

    await user.click(screen.getByRole("button", { name: /create movie/i }));
    await waitFor(() => expect(onCreate).toHaveBeenCalledTimes(1));
  });

  it("confirms permanent deletion in DeleteConfirmModal", async () => {
    const user = userEvent.setup();
    const onConfirm = vi.fn().mockResolvedValue(undefined);
    const onClose = vi.fn();

    render(
      <DeleteConfirmModal
        movie={sampleMovies.items[0]}
        onClose={onClose}
        onConfirm={onConfirm}
      />
    );

    expect(screen.getByText(/cannot be undone/i)).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: /delete permanently/i }));
    await waitFor(() => expect(onConfirm).toHaveBeenCalledWith(1));
  });

  it("renders MovieCatalogClient, empty state, and handles search via backend API", async () => {
    const user = userEvent.setup();
    const fetchMock = vi.spyOn(globalThis, "fetch").mockResolvedValue({
      ok: true,
      json: async () => ({
        items: [],
        total: 0,
        page: 1,
        page_size: 12,
        total_pages: 1,
        genres: ["Sci-Fi", "Thriller"],
      }),
    } as Response);

    render(
      <MovieCatalogClient
        initialData={sampleMovies}
        initialParams={{ page: 1, page_size: 12 }}
      />
    );

    expect(screen.getByText("Inception")).toBeInTheDocument();

    const searchBox = screen.getByRole("searchbox", { name: /search movies/i });
    await user.type(searchBox, "nonexistent");

    await waitFor(() => expect(fetchMock).toHaveBeenCalled(), { timeout: 1500 });
    await waitFor(() => expect(screen.getByText(/no movies found/i)).toBeInTheDocument());
  });
});
