"use client";

import Link from "next/link";
import { Film, Plus } from "lucide-react";

interface NavbarProps {
  onAddClick?: () => void;
}

export function Navbar({ onAddClick }: NavbarProps) {
  return (
    <header className="sticky top-0 z-30 border-b border-white/10 bg-[#090b10]/85 backdrop-blur-md">
      <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-4 sm:px-6 lg:px-8">
        <Link
          href="/"
          className="group flex items-center gap-3 text-white transition-opacity hover:opacity-90"
        >
          <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-amber-400 to-rose-500 text-slate-950 shadow-lg shadow-amber-500/20">
            <Film className="h-5 w-5" aria-hidden="true" />
          </span>
          <div>
            <span className="block text-lg font-bold tracking-tight">Movyo</span>
            <span className="block text-xs text-zinc-400">Cinema Catalog</span>
          </div>
        </Link>

        <nav aria-label="Primary navigation" className="flex items-center gap-3">
          <Link
            href="/"
            className="rounded-lg px-3 py-2 text-sm font-medium text-zinc-300 transition-colors hover:bg-white/5 hover:text-white"
          >
            Catalog
          </Link>
          {onAddClick && (
            <button
              type="button"
              onClick={onAddClick}
              className="inline-flex items-center gap-2 rounded-lg bg-amber-400 px-4 py-2 text-sm font-semibold text-slate-950 shadow-md shadow-amber-500/20 transition-all hover:bg-amber-300 focus:outline-none focus:ring-2 focus:ring-amber-400 focus:ring-offset-2 focus:ring-offset-[#090b10]"
            >
              <Plus className="h-4 w-4" aria-hidden="true" />
              Add Movie
            </button>
          )}
        </nav>
      </div>
    </header>
  );
}
