// Types des réponses de l'API (à remplacer plus tard par les types générés
// depuis l'OpenAPI avec `npm run api:types`).

export type PayerType = "insurer" | "tpa" | "mutual" | "cmu" | "company" | "other";
export type PayerChannel = "sante_connect" | "portal" | "email" | "paper" | "other";
export type DocumentType = "card" | "authorization" | "prescription" | "invoice" | "other";

export type Convention = {
  id: string;
  coverage_rate: number;
  ceiling_per_claim: number | null;
  payment_delay_days: number;
  required_documents: DocumentType[];
  batch_format: string | null;
  valid_from: string;
  valid_to: string | null;
};

export type Payer = {
  id: string;
  name: string;
  payer_type: PayerType;
  channel: PayerChannel;
  contact_email: string | null;
  contact_phone: string | null;
  is_active: boolean;
  current_convention: Convention | null;
};

export type PayerDetail = Payer & { conventions: Convention[] };
