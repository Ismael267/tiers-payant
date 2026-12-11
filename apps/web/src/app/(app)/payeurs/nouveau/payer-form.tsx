"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";

import {
  ConventionFields,
  emptyConvention,
  toConventionBody,
} from "@/components/convention-fields";
import { apiError, todayIso } from "@/lib/format";
import { CHANNEL_LABELS, options, PAYER_TYPE_LABELS } from "@/lib/labels";
import type { PayerChannel, PayerType } from "@/lib/types";

export function PayerForm() {
  const router = useRouter();
  const [name, setName] = useState("");
  const [payerType, setPayerType] = useState<PayerType>("insurer");
  const [channel, setChannel] = useState<PayerChannel>("sante_connect");
  const [email, setEmail] = useState("");
  const [phone, setPhone] = useState("");
  const [withConvention, setWithConvention] = useState(true);
  const [convention, setConvention] = useState(emptyConvention(todayIso()));
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    setError(null);
    if (name.trim().length < 2) {
      setError("Indiquez le nom du payeur.");
      return;
    }
    let conventionBody: object | undefined;
    if (withConvention) {
      const parsed = toConventionBody(convention);
      if (parsed.error) {
        setError(parsed.error);
        return;
      }
      conventionBody = parsed.body;
    }

    setSaving(true);
    try {
      const res = await fetch("/api/payers", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          name,
          payer_type: payerType,
          channel,
          contact_email: email.trim() || null,
          contact_phone: phone.trim() || null,
          convention: conventionBody ?? null,
        }),
      });
      if (!res.ok) {
        setError(await apiError(res));
        return;
      }
      const payer = await res.json();
      router.push(`/payeurs/${payer.id}`);
      router.refresh();
    } catch {
      setError("Serveur injoignable. Vérifiez votre connexion.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <form onSubmit={onSubmit} noValidate>
      <section className="card">
        <h2>Payeur</h2>
        <div className="form-grid">
          <label className="field">
            Nom
            <input value={name} onChange={(e) => setName(e.target.value)} placeholder="Ex. NSIA Assurances" />
          </label>
          <label className="field">
            Type
            <select value={payerType} onChange={(e) => setPayerType(e.target.value as PayerType)}>
              {options(PAYER_TYPE_LABELS).map((o) => (
                <option key={o.value} value={o.value}>{o.label}</option>
              ))}
            </select>
          </label>
          <label className="field">
            Canal d&apos;envoi des dossiers
            <select value={channel} onChange={(e) => setChannel(e.target.value as PayerChannel)}>
              {options(CHANNEL_LABELS).map((o) => (
                <option key={o.value} value={o.value}>{o.label}</option>
              ))}
            </select>
          </label>
          <label className="field">
            Email de contact
            <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} />
          </label>
          <label className="field">
            Téléphone de contact
            <input value={phone} onChange={(e) => setPhone(e.target.value)} placeholder="+225 …" />
          </label>
        </div>
      </section>

      <section className="card">
        <h2>Convention</h2>
        <label className="checks" style={{ marginBottom: withConvention ? 16 : 0 }}>
          <span>
            <input
              type="checkbox"
              checked={withConvention}
              onChange={(e) => setWithConvention(e.target.checked)}
            />{" "}
            Saisir les conditions maintenant
          </span>
        </label>
        {withConvention && <ConventionFields value={convention} onChange={setConvention} />}
      </section>

      {error && <p role="alert" className="error">{error}</p>}
      <div className="actions">
        <button type="submit" className="btn btn-primary" disabled={saving}>
          {saving ? "Enregistrement…" : "Enregistrer"}
        </button>
        <Link href="/payeurs" className="btn">Annuler</Link>
      </div>
    </form>
  );
}
