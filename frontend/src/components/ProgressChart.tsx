import React from "react";

interface ChartItem {
  label: string;
  value: number;
}

export default function ProgressChart({
  title,
  data,
}: {
  title: string;
  data: ChartItem[];
}) {
  const maxValue = Math.max(...data.map((d) => d.value), 1);

  return (
    <div
      style={{
        border: "1px solid #e5e7eb",
        borderRadius: 16,
        padding: 20,
        background: "#fff",
      }}
    >
      <h3 style={{ marginTop: 0, marginBottom: 16 }}>{title}</h3>

      <div style={{ display: "grid", gap: 12 }}>
        {data.map((item, index) => (
          <div key={`${item.label}-${index}`}>
            <div
              style={{
                display: "flex",
                justifyContent: "space-between",
                marginBottom: 6,
                fontSize: 14,
              }}
            >
              <span>{item.label}</span>
              <span>{item.value}</span>
            </div>
            <div
              style={{
                height: 12,
                background: "#e5e7eb",
                borderRadius: 999,
                overflow: "hidden",
              }}
            >
              <div
                style={{
                  width: `${(item.value / maxValue) * 100}%`,
                  height: "100%",
                  background: "#111827",
                }}
              />
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}