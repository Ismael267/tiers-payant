const fcfa = new Intl.NumberFormat("fr-FR");

/** 1500000 -> "1 500 000 FCFA" */
export function formatFcfa(amount: number | null | undefined): string {
  return amount == null ? "—" : `${fcfa.format(amount)} FCFA`;
}

/** "2027-01-15" -> "15/01/2027" (sans décalage de fuseau horaire) */
export function formatDate(iso: string | null | undefined): string {
  if (!iso) return "—";
  const [y, m, d] = iso.split("-");
  return `${d}/${m}/${y}`;
}

export function todayIso(): string {
  const now = new Date();
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}`;
}

/** Message d'erreur lisible à partir d'une réponse FastAPI. */
export async function apiError(res: Response): Promise<string> {
  try {
    const body = await res.json();
    if (typeof body.detail === "string") return body.detail;
    if (Array.isArray(body.detail)) return "Certaines valeurs sont invalides. Vérifiez le formulaire.";
  } catch {
    /* réponse non JSON */
  }
  return res.status === 403 ? "Vous n'avez pas les droits pour cette action." : "Une erreur est survenue.";
}
