import "server-only";

/** Endereço interno da API, usado pelo servidor do Next (DAL e rewrite de /api). */
export function urlDaApi(): string {
  return process.env.API_URL ?? "http://127.0.0.1:8000";
}
