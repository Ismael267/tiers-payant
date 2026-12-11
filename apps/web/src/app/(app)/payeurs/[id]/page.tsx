import Link from "next/link";
import { notFound } from "next/navigation";

import { apiFetch, canManageBilling, getMe } from "@/lib/api";
import { formatDate, formatFcfa, todayIso } from "@/lib/format";
import { CHANNEL_LABELS, DOCUMENT_LABELS, PAYER_TYPE_LABELS } from "@/lib/labels";
import type { PayerDetail } from "@/lib/types";
import { NewConventionForm, ToggleActive } from "./payer-actions";

export default async function PayerPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const [me, res] = await Promise.all([getMe(), apiFetch(`/payers/${id}`)]);
  if (res.status === 404 || res.status === 422) notFound();
  if (!res.ok) return <p className="error">Impossible de charger ce payeur.</p>;

  const payer: PayerDetail = await res.json();
  const canEdit = me ? canManageBilling(me.role) : false;
  const current = payer.current_convention;
  const today = todayIso(); // dates ISO : la comparaison de chaînes suffit
  const upcoming = payer.conventions.find((c) => c.valid_from > today);

  return (
    <>
      <p style={{ margin: "0 0 8px" }}>
        <Link href="/payeurs">← Payeurs</Link>
      </p>
      <div className="page-head">
        <div>
          <h1>{payer.name}</h1>
          <p className="muted" style={{ margin: "4px 0 0" }}>
            {PAYER_TYPE_LABELS[payer.payer_type]} · {CHANNEL_LABELS[payer.channel]}
            {!payer.is_active && " · Désactivé"}
          </p>
        </div>
        {canEdit && <ToggleActive payerId={payer.id} isActive={payer.is_active} />}
      </div>

      <section className="card">
        <h2>Conditions en vigueur</h2>
        {current ? (
          <dl className="facts">
            <dt>Taux de prise en charge</dt>
            <dd>{current.coverage_rate} %</dd>
            <dt>Plafond par dossier</dt>
            <dd>{current.ceiling_per_claim ? formatFcfa(current.ceiling_per_claim) : "Aucun"}</dd>
            <dt>Délai de paiement prévu</dt>
            <dd>{current.payment_delay_days} jours</dd>
            <dt>Pièces exigées</dt>
            <dd>
              {current.required_documents.length
                ? current.required_documents.map((d) => DOCUMENT_LABELS[d]).join(", ")
                : "Aucune"}
            </dd>
            <dt>Période</dt>
            <dd>
              Depuis le {formatDate(current.valid_from)}
              {current.valid_to ? ` jusqu'au ${formatDate(current.valid_to)}` : ""}
            </dd>
          </dl>
        ) : upcoming ? (
          <p className="muted" style={{ margin: 0 }}>
            Aucune convention en vigueur aujourd&apos;hui. La prochaine commence le{" "}
            {formatDate(upcoming.valid_from)}.
          </p>
        ) : (
          <p className="muted" style={{ margin: 0 }}>
            Aucune convention en vigueur aujourd&apos;hui. Les dossiers de ce payeur ne pourront
            pas être calculés tant qu&apos;elle n&apos;est pas saisie.
          </p>
        )}
      </section>

      {canEdit && (
        <div style={{ marginBottom: 20 }}>
          <NewConventionForm payerId={payer.id} hasCurrent={current !== null} />
        </div>
      )}

      <section className="card">
        <h2>Contact</h2>
        <dl className="facts">
          <dt>Email</dt>
          <dd>{payer.contact_email ?? "—"}</dd>
          <dt>Téléphone</dt>
          <dd>{payer.contact_phone ?? "—"}</dd>
        </dl>
      </section>

      {payer.conventions.length > 0 && (
        <section className="card table-wrap">
          <h2>Historique des conventions</h2>
          <table>
            <thead>
              <tr>
                <th>Période</th>
                <th className="num">Taux</th>
                <th className="num">Plafond</th>
                <th className="num">Délai</th>
                <th>Pièces exigées</th>
              </tr>
            </thead>
            <tbody>
              {payer.conventions.map((c) => (
                <tr key={c.id}>
                  <td>
                    {formatDate(c.valid_from)} → {c.valid_to ? formatDate(c.valid_to) : "sans fin"}
                    {current?.id === c.id && (
                      <> <span className="badge badge-success">En vigueur</span></>
                    )}
                    {c.valid_from > today && (
                      <> <span className="badge">À venir</span></>
                    )}
                  </td>
                  <td className="num">{c.coverage_rate} %</td>
                  <td className="num">{formatFcfa(c.ceiling_per_claim)}</td>
                  <td className="num">{c.payment_delay_days} j</td>
                  <td>{c.required_documents.map((d) => DOCUMENT_LABELS[d]).join(", ") || "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>
      )}
    </>
  );
}
