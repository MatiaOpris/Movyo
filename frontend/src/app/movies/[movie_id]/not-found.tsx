import Link from "next/link";
import { Film } from "lucide-react";
import { Navbar } from "@/components/Navbar";

export default function MovieNotFound() {
  return (
    <div className="min-h-screen">
      <Navbar />
      <main className="mx-auto flex max-w-xl flex-col items-center justify-center px-4 py-24 text-center">
        <span className="flex h-14 w-14 items-center justify-center rounded-2xl border border-white/10 bg-[#121620] text-amber-400">
          <Film className="h-7 w-7" aria-hidden="true" />
        </span>
        <h1 className="mt-5 text-2xl font-bold text-white">Movie Not Found</h1>
        <p className="mt-2 text-sm text-zinc-400">
          The movie you are looking for does not exist or may have been removed from the catalog.
        </p>
        <Link
          href="/"
          className="mt-6 rounded-xl bg-amber-400 px-5 py-2.5 text-sm font-semibold text-slate-950 transition-colors hover:bg-amber-300"
        >
          Return to Catalog
        </Link>
      </main>
    </div>
  );
}
