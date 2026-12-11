import { redirect } from "next/navigation";

import { canManageBilling, getMe } from "@/lib/api";
import { PayerForm } from "./payer-form";

export default async function NewPayerPage() {
  const me = await getMe();
  if (!me || !canManageBilling(me.role)) redirect("/payeurs");

  return (
    <>
      <div className="page-head">
        <h1>Nouveau payeur</h1>
      </div>
      <PayerForm />
    </>
  );
}
