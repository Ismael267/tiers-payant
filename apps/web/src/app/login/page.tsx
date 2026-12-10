"use client";

import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";

export default function LoginPage() {
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    setError(null);
    if (!email || !password) {
      setError("Saisissez votre email et votre mot de passe.");
      return;
    }
    setLoading(true);
    try {
      const res = await fetch("/api/auth/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email, password }),
      });
      if (res.ok) {
        router.replace("/");
        router.refresh();
        return;
      }
      setError(
        res.status === 401
          ? "Email ou mot de passe incorrect."
          : "Connexion impossible. Réessayez dans un instant.",
      );
    } catch {
      setError("Serveur injoignable. Vérifiez votre connexion.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <main style={styles.page}>
      <form onSubmit={onSubmit} style={styles.card} noValidate>
        <h1 style={{ margin: 0, fontSize: 22 }}>Tiers Payant</h1>
        <p style={{ margin: "4px 0 20px", color: "#555" }}>Connectez-vous à votre clinique</p>

        <label style={styles.label}>
          Email
          <input
            type="email"
            autoComplete="username"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            style={styles.input}
          />
        </label>

        <label style={styles.label}>
          Mot de passe
          <input
            type="password"
            autoComplete="current-password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            style={styles.input}
          />
        </label>

        {error && (
          <p role="alert" style={{ color: "#b42318", margin: "0 0 12px" }}>
            {error}
          </p>
        )}

        <button type="submit" disabled={loading} style={styles.button}>
          {loading ? "Connexion…" : "Se connecter"}
        </button>
      </form>
    </main>
  );
}

const styles: Record<string, React.CSSProperties> = {
  page: { minHeight: "100vh", display: "grid", placeItems: "center", background: "#f6f7f9", padding: 16 },
  card: { width: "100%", maxWidth: 380, background: "#fff", padding: 28, borderRadius: 12, border: "1px solid #e4e7ec" },
  label: { display: "grid", gap: 6, marginBottom: 14, fontSize: 14 },
  input: { padding: "10px 12px", fontSize: 16, border: "1px solid #d0d5dd", borderRadius: 8 },
  button: { width: "100%", padding: "12px", fontSize: 16, border: 0, borderRadius: 8, background: "#0f6e56", color: "#fff", cursor: "pointer" },
};
