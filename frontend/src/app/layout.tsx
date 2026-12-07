import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Movyo — Cinematic Movie Catalog",
  description: "Discover, search, and curate movies with Movyo.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className="dark">
      <body className="antialiased selection:bg-amber-500/30 selection:text-amber-100">
        {children}
      </body>
    </html>
  );
}
