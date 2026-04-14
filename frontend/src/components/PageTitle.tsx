import React from "react";

export default function PageTitle({
  title,
  subtitle,
}: {
  title: string;
  subtitle?: string;
}) {
  return (
    <div style={{ marginBottom: 24 }}>
      <h1 style={{ fontSize: 28, fontWeight: 700, marginBottom: 8 }}>{title}</h1>
      {subtitle ? (
        <p style={{ color: "#4b5563", margin: 0 }}>{subtitle}</p>
      ) : null}
    </div>
  );
}