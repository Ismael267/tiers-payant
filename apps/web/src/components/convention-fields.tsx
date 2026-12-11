"use client";

import { DOCUMENT_LABELS, options } from "@/lib/labels";
import type { DocumentType } from "@/lib/types";

export type ConventionDraft = {
  coverage_rate: string;
  ceiling_per_claim: string;
  payment_delay_days: string;
  required_documents: DocumentType[];
  valid_from: string;
};

export function emptyConvention(validFrom: string): ConventionDraft {
  return {
    coverage_rate: "80",
    ceiling_per_claim: "",
    payment_delay_days: "60",
    required_documents: ["authorization", "invoice"],
    valid_from: validFrom,
  };
}

/** Convertit le brouillon du formulaire en corps de requête, ou renvoie une erreur. */
export function toConventionBody(draft: ConventionDraft): { body?: object; error?: string } {
  const rate = Number(draft.coverage_rate);
  if (draft.coverage_rate === "" || !Number.isInteger(rate) || rate < 0 || rate > 100) {
    return { error: "Le taux doit être un nombre entier entre 0 et 100." };
  }
  const delay = Number(draft.payment_delay_days);
  if (draft.payment_delay_days === "" || !Number.isInteger(delay) || delay < 0 || delay > 365) {
    return { error: "Le délai de paiement doit être un nombre de jours entre 0 et 365." };
  }
  const ceilingRaw = draft.ceiling_per_claim.replace(/\s/g, "");
  const ceiling = ceilingRaw === "" ? null : Number(ceilingRaw);
  if (ceiling !== null && (!Number.isInteger(ceiling) || ceiling <= 0)) {
    return { error: "Le plafond doit être un montant positif en FCFA, ou rester vide." };
  }
  if (!draft.valid_from) return { error: "Indiquez la date d'entrée en vigueur." };
  return {
    body: {
      coverage_rate: rate,
      payment_delay_days: delay,
      ceiling_per_claim: ceiling,
      required_documents: draft.required_documents,
      valid_from: draft.valid_from,
    },
  };
}

export function ConventionFields({
  value,
  onChange,
}: {
  value: ConventionDraft;
  onChange: (next: ConventionDraft) => void;
}) {
  const set = (patch: Partial<ConventionDraft>) => onChange({ ...value, ...patch });

  function toggleDoc(doc: DocumentType, checked: boolean) {
    const docs = checked
      ? [...value.required_documents, doc]
      : value.required_documents.filter((d) => d !== doc);
    set({ required_documents: docs });
  }

  return (
    <>
      <div className="form-grid">
        <label className="field">
          Taux de prise en charge (%)
          <input
            inputMode="numeric"
            value={value.coverage_rate}
            onChange={(e) => set({ coverage_rate: e.target.value })}
          />
        </label>
        <label className="field">
          Plafond par dossier (FCFA)
          <input
            inputMode="numeric"
            placeholder="Aucun"
            value={value.ceiling_per_claim}
            onChange={(e) => set({ ceiling_per_claim: e.target.value })}
          />
        </label>
        <label className="field">
          Délai de paiement prévu (jours)
          <input
            inputMode="numeric"
            value={value.payment_delay_days}
            onChange={(e) => set({ payment_delay_days: e.target.value })}
          />
          <small>Sert à calculer l&apos;échéance des bordereaux.</small>
        </label>
        <label className="field">
          En vigueur à partir du
          <input
            type="date"
            value={value.valid_from}
            onChange={(e) => set({ valid_from: e.target.value })}
          />
        </label>
      </div>
      <fieldset>
        <legend>Pièces exigées pour chaque dossier</legend>
        <div className="checks">
          {options(DOCUMENT_LABELS).map(({ value: doc, label }) => (
            <label key={doc}>
              <input
                type="checkbox"
                checked={value.required_documents.includes(doc)}
                onChange={(e) => toggleDoc(doc, e.target.checked)}
              />
              {label}
            </label>
          ))}
        </div>
      </fieldset>
    </>
  );
}
