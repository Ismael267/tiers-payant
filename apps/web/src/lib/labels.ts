import type { DocumentType, PayerChannel, PayerType } from "./types";

export const PAYER_TYPE_LABELS: Record<PayerType, string> = {
  insurer: "Compagnie d'assurance",
  tpa: "Gestionnaire de tiers payant",
  mutual: "Mutuelle",
  cmu: "CMU / CNAM",
  company: "Entreprise",
  other: "Autre",
};

export const CHANNEL_LABELS: Record<PayerChannel, string> = {
  sante_connect: "ASACI Santé Connect",
  portal: "Portail du payeur",
  email: "Email",
  paper: "Papier",
  other: "Autre",
};

export const DOCUMENT_LABELS: Record<DocumentType, string> = {
  card: "Carte d'assuré",
  authorization: "Bon de prise en charge",
  prescription: "Ordonnance",
  invoice: "Facture",
  other: "Autre pièce",
};

export function options<T extends string>(labels: Record<T, string>) {
  return (Object.entries(labels) as [T, string][]).map(([value, label]) => ({ value, label }));
}
