"use client";

import Link from "next/link";

export default function Navbar() {
  return (
    <nav style={styles.nav}>
      <div style={styles.brand}>IELTS AI Coach</div>
      <div style={styles.links}>
        <Link href="/">Home</Link>
        <Link href="/users">Users</Link>
        <Link href="/exam">Question Bank</Link>
        <Link href="/exam/practice">Practice</Link>
        <Link href="/listening">Listening</Link>
        <Link href="/reading">Reading</Link>
        <Link href="/writing">Writing</Link>
        <Link href="/speaking">Speaking</Link>
        <Link href="/knowledge">Knowledge</Link>
        <Link href="/techniques">Techniques</Link>
      </div>
    </nav>
  );
}

const styles: Record<string, React.CSSProperties> = {
  nav: {
    display: "flex",
    justifyContent: "space-between",
    alignItems: "center",
    padding: "16px 24px",
    borderBottom: "1px solid #e5e7eb",
    background: "#ffffff",
    flexWrap: "wrap",
    gap: 12,
  },
  brand: {
    fontSize: 20,
    fontWeight: 700,
  },
  links: {
    display: "flex",
    gap: 16,
    flexWrap: "wrap",
  },
};
