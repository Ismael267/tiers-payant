import "server-only";
import { cookies } from "next/headers";

// Appels à l'API depuis le serveur Next.js (composants serveur).
// Le cookie de session du navigateur est transmis à l'API.
const API_URL = process.env.API_URL ?? "http://localhost:8000";
export const COOKIE_NAME = "access_token";

export type Role = "reception" | "billing" | "manager" | "admin";

export type Me = {
  id: string;
  full_name: string;
  email: string;
  role: Role;
  clinic_id: string;
  clinic_name: string;
};

export async function apiFetch(path: string, init: RequestInit = {}): Promise<Response> {
  const token = (await cookies()).get(COOKIE_NAME)?.value;
  const headers = new Headers(init.headers);
  if (token) headers.set("Cookie", `${COOKIE_NAME}=${token}`);
  return fetch(`${API_URL}${path}`, { ...init, headers, cache: "no-store" });
}

/** Utilisateur connecté, ou null si la session est absente ou expirée. */
export async function getMe(): Promise<Me | null> {
  try {
    const res = await apiFetch("/auth/me");
    return res.ok ? ((await res.json()) as Me) : null;
  } catch {
    return null;
  }
}

/** Rôles autorisés à modifier les payeurs et la facturation. */
export function canManageBilling(role: Role): boolean {
  return role === "manager" || role === "billing" || role === "admin";
}

export const ROLE_LABELS: Record<Role, string> = {
  reception: "Accueil",
  billing: "Facturation",
  manager: "Gérant",
  admin: "Administrateur",
};
