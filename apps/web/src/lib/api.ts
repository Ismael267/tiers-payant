// Client minimal vers l'API FastAPI. Les types seront générés depuis
// l'OpenAPI avec `npm run api:types` une fois les premiers endpoints écrits.
const API_URL = process.env.API_URL ?? "http://localhost:8000";

export async function getHealth(): Promise<{ status: string } | null> {
  try {
    const res = await fetch(`${API_URL}/health`, { cache: "no-store" });
    return res.ok ? await res.json() : null;
  } catch {
    return null;
  }
}
