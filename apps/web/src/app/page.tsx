import { getHealth } from "@/lib/api";

export const dynamic = "force-dynamic";

export default async function Home() {
  const health = await getHealth();
  return (
    <main style={{ maxWidth: 720, margin: "4rem auto", padding: "0 1rem" }}>
      <h1>Tiers Payant</h1>
      <p>Suivez ce que chaque assureur doit à votre clinique.</p>
      <p>
        API : {health ? <strong>connectée</strong> : <strong>injoignable</strong>}
      </p>
    </main>
  );
}
