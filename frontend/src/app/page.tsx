import Link from "next/link";
import SectionCard from "@/components/SectionCard";

export default function HomePage() {
  return (
    <>
      <section style={{ padding: "48px 0 28px 0" }}>
        <div className="hero-title">IELTS AI Coach</div>
        <div className="hero-subtitle">
          Diagnosis, daily planning, writing feedback, speaking practice, knowledge support,
          and personalized IELTS training in one place.
        </div>
      </section>

      <SectionCard title="Start Training">
        <div style={{ display: "flex", gap: 12, flexWrap: "wrap" }}>
          <Link href="/users">
            <button className="primary-btn">Manage Users</button>
          </Link>
          <Link href="/writing">
            <button className="secondary-btn">Writing Practice</button>
          </Link>
          <Link href="/speaking">
            <button className="secondary-btn">Speaking Practice</button>
          </Link>
          <Link href="/knowledge">
            <button className="secondary-btn">AI Knowledge</button>
          </Link>
        </div>
      </SectionCard>
    </>
  );
}