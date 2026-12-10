"use client";

import { useRouter } from "next/navigation";

export function LogoutButton() {
  const router = useRouter();

  async function logout() {
    await fetch("/api/auth/logout", { method: "POST" });
    router.replace("/login");
    router.refresh();
  }

  return (
    <button
      onClick={logout}
      style={{ padding: "8px 14px", border: "1px solid #d0d5dd", borderRadius: 8, background: "#fff", cursor: "pointer" }}
    >
      Se déconnecter
    </button>
  );
}
