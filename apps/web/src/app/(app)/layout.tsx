import Link from "next/link";
import { redirect } from "next/navigation";
import type { ReactNode } from "react";

import { LogoutButton } from "@/components/logout-button";
import { getMe, ROLE_LABELS } from "@/lib/api";

export const dynamic = "force-dynamic";

// Mise en page de toutes les pages connectées.
export default async function AppLayout({ children }: { children: ReactNode }) {
  const me = await getMe();
  if (!me) redirect("/login");

  return (
    <>
      <header className="topbar">
        <div className="topbar-inner">
          <span className="brand">{me.clinic_name}</span>
          <nav>
            <Link href="/">Tableau de bord</Link>
            <Link href="/payeurs">Payeurs</Link>
          </nav>
          <span className="user">
            {me.full_name} · {ROLE_LABELS[me.role]}
          </span>
          <LogoutButton />
        </div>
      </header>
      <main className="container">{children}</main>
    </>
  );
}
