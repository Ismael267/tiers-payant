import Link from "next/link";

export default function Dashboard() {
  return (
    <>
      <div className="page-head">
        <h1>Tableau de bord</h1>
      </div>
      <section className="card">
        <h2>Créances par payeur</h2>
        <p className="muted" style={{ margin: 0 }}>
          Les sommes dues apparaîtront ici une fois les bordereaux saisis. Commencez par{" "}
          <Link href="/payeurs">paramétrer vos payeurs</Link>.
        </p>
      </section>
    </>
  );
}
