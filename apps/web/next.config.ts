import type { NextConfig } from "next";

// Rewrites são resolvidos no build. Na Vercel (VERCEL=1), faltar API_URL quebraria o login em
// produção caindo no localhost, então o build falha. Local, CI e `next typegen` usam o padrão.
if (process.env.VERCEL && !process.env.API_URL) {
  throw new Error(
    "Defina API_URL (endereço da API) nas variáveis do projeto na Vercel.",
  );
}
const apiUrl = process.env.API_URL ?? "http://127.0.0.1:8000";

const nextConfig: NextConfig = {
  cacheComponents: true,
  partialPrefetching: true,
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
  // O navegador só fala com a própria origem; o Next repassa /api/* para a API (ADR 0004).
  async rewrites() {
    return [{ source: "/api/:path*", destination: `${apiUrl}/:path*` }];
  },
};

export default nextConfig;
