import Link from "next/link";

import { apiFetch, canManageBilling, getMe } from "@/lib/api";
import { formatFcfa } from "@/lib/format";
import { CHANNEL_LABELS, PAYER_TYPE_LABELS } from "@/lib/labels";
import type { Payer } from "@/lib/types";

export default async function PayersPage() {
  const [me, res] = await Promise.all([getMe(), apiFetch("/payers?include_inactive=true")]);
  const payers: Payer[] = res.ok ? await res.json() : [];
  const canEdit = me ? canManageBilling(me.role) : false;

  return (
    <>
      <div className="page-head">
        <div>
          <h1>Payeurs</h1>
          <p className="muted" style={{ margin: "4px 0 0" }}>
            Assureurs, gestionnaires, mutuelles et CMU, avec leurs conditions de prise en charge.
          </p>
        </div>
        {canEdit && (
          <Link className="btn btn-primary" href="/payeurs/nouveau">
            Ajouter un payeur
          </Link>
        )}
      </div>

      {!res.ok && <p className="error">Impossible de charger les payeurs.</p>}

      {res.ok && payers.length === 0 ? (
        <section className="card">
          <p className="muted" style={{ margin: 0 }}>
            Aucun payeur pour l&apos;instant.
            {canEdit && " Ajoutez les assureurs et mutuelles avec lesquels votre clinique travaille."}
          </p>
        </section>
      ) : (
        <div className="card table-wrap" style={{ padding: 0 }}>
          <table>
            <thead>
              <tr>
                <th>Nom</th>
                <th>Type</th>
                <th>Canal</th>
                <th className="num">Taux</th>
                <th className="num">Plafond / dossier</th>
                <th className="num">Délai de paiement</th>
                <th>Statut</th>
              </tr>
            </thead>
            <tbody>
              {payers.map((p) => {
                const c = p.current_convention;
                return (
                  <tr key={p.id} className={p.is_active ? undefined : "inactive"}>
                    <td>
                      <Link href={`/payeurs/${p.id}`}>{p.name}</Link>
                    </td>
                    <td>{PAYER_TYPE_LABELS[p.payer_type]}</td>
                    <td>{CHANNEL_LABELS[p.channel]}</td>
                    <td className="num">{c ? `${c.coverage_rate} %` : "—"}</td>
                    <td className="num">{c ? formatFcfa(c.ceiling_per_claim) : "—"}</td>
                    <td className="num">{c ? `${c.payment_delay_days} j` : "—"}</td>
                    <td>
                      {!p.is_active ? (
                        <span className="badge">Désactivé</span>
                      ) : c ? (
                        <span className="badge badge-success">Actif</span>
                      ) : (
                        <span className="badge">Sans convention</span>
                      )}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </>
  );
}
