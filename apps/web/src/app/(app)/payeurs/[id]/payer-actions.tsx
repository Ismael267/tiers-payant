"use client";

import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";

import {
  ConventionFields,
  emptyConvention,
  toConventionBody,
} from "@/components/convention-fields";
import { apiError, todayIso } from "@/lib/format";

/** Activer / désactiver un payeur. */
export function ToggleActive({ payerId, isActive }: { payerId: string; isActive: boolean }) {
  const router = useRouter();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function toggle() {
    setBusy(true);
    setError(null);
    const res = await fetch(`/api/payers/${payerId}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ is_active: !isActive }),
    });
    setBusy(false);
    if (!res.ok) {
      setError(await apiError(res));
      return;
    }
    router.refresh();
  }

  return (
    <div>
      <button className="btn" onClick={toggle} disabled={busy}>
        {isActive ? "Désactiver ce payeur" : "Réactiver ce payeur"}
      </button>
      {error && <p role="alert" className="error">{error}</p>}
    </div>
  );
}

/** Ajouter une nouvelle version de la convention. */
export function NewConventionForm({ payerId, hasCurrent }: { payerId: string; hasCurrent: boolean }) {
  const router = useRouter();
  const [open, setOpen] = useState(!hasCurrent);
  const [draft, setDraft] = useState(emptyConvention(todayIso()));
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    setError(null);
    const parsed = toConventionBody(draft);
    if (parsed.error) {
      setError(parsed.error);
      return;
    }
    setSaving(true);
    try {
      const res = await fetch(`/api/payers/${payerId}/conventions`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(parsed.body),
      });
      if (!res.ok) {
        setError(await apiError(res));
        return;
      }
      setOpen(false);
      setDraft(emptyConvention(todayIso()));
      router.refresh();
    } catch {
      setError("Serveur injoignable. Vérifiez votre connexion.");
    } finally {
      setSaving(false);
    }
  }

  if (!open) {
    return (
      <button className="btn" onClick={() => setOpen(true)}>
        Nouvelle convention
      </button>
    );
  }

  return (
    <form onSubmit={onSubmit} noValidate className="card">
      <h2>{hasCurrent ? "Nouvelle convention" : "Saisir la convention"}</h2>
      {hasCurrent && (
        <p className="muted" style={{ marginTop: 0 }}>
          La convention actuelle sera automatiquement close la veille de la date d&apos;entrée en
          vigueur. Les dossiers déjà saisis gardent leurs anciennes conditions.
        </p>
      )}
      <ConventionFields value={draft} onChange={setDraft} />
      {error && <p role="alert" className="error">{error}</p>}
      <div className="actions">
        <button type="submit" className="btn btn-primary" disabled={saving}>
          {saving ? "Enregistrement…" : "Enregistrer la convention"}
        </button>
        {hasCurrent && (
          <button type="button" className="btn" onClick={() => setOpen(false)}>
            Annuler
          </button>
        )}
      </div>
    </form>
  );
}
