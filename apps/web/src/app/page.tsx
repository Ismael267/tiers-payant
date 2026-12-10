import { redirect } from "next/navigation";

import { getMe, ROLE_LABELS } from "@/lib/api";
import { LogoutButton } from "./logout-button";

export const dynamic = "force-dynamic";

export default async function Home() {
  const me = await getMe();
  if (!me) redirect("/login");

  return (
    <main style={{ maxWidth: 960, margin: "0 auto", padding: "24px 16px" }}>
      <header style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 12 }}>
        <div>
          <h1 style={{ margin: 0, fontSize: 22 }}>{me.clinic_name}</h1>
          <p style={{ margin: "4px 0 0", color: "#555" }}>
            {me.full_name} · {ROLE_LABELS[me.role]}
          </p>
        </div>
        <LogoutButton />
      </header>

      <section style={{ marginTop: 32, padding: 20, border: "1px solid #e4e7ec", borderRadius: 12 }}>
        <h2 style={{ marginTop: 0, fontSize: 18 }}>Tableau de bord</h2>
        <p style={{ color: "#555", marginBottom: 0 }}>
          Les créances par payeur apparaîtront ici une fois les payeurs et les bordereaux saisis.
        </p>
      </section>
    </main>
  );
}
