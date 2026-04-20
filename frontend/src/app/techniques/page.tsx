"use client";

import { useEffect, useState } from "react";
import PageTitle from "@/components/PageTitle";
import SectionCard from "@/components/SectionCard";
import {
  TechniqueSource,
  getTechniqueSources,
  techniquePdfUrl,
} from "@/services/techniques";

export default function TechniquesPage() {
  const [sources, setSources] = useState<TechniqueSource[]>([]);
  const [selected, setSelected] = useState<TechniqueSource | null>(null);
  const [page, setPage] = useState(1);
  const [error, setError] = useState("");

  useEffect(() => {
    async function loadSources() {
      try {
        const data = await getTechniqueSources();
        setSources(data);
        const first = data.find((item) => item.exists) ?? data[0] ?? null;
        setSelected(first);
        setPage(1);
      } catch {
        setError("Unable to load technique PDFs.");
      }
    }

    void loadSources();
  }, []);

  return (
    <>
      <PageTitle
        title="Technique Library"
        subtitle="Open and read IELTS technique PDFs directly."
      />

      {error ? <div style={styles.error}>{error}</div> : null}

      <div style={styles.layout}>
        <SectionCard title="PDFs">
          <div style={styles.sourceList}>
            {sources.map((source) => (
              <button
                key={source.id}
                type="button"
                style={{
                  ...styles.sourceButton,
                  borderColor: selected?.id === source.id ? "#111827" : "#d1d5db",
                  opacity: source.exists ? 1 : 0.55,
                }}
                onClick={() => {
                  setSelected(source);
                  setPage(1);
                }}
              >
                <strong>{source.title}</strong>
                <span>{source.category}</span>
                <small>
                  {source.exists
                    ? `${formatSize(source.size)} · ${source.page_count} pages`
                    : "File missing"}
                </small>
              </button>
            ))}
          </div>
        </SectionCard>

        <SectionCard title={selected?.title || "PDF Viewer"}>
          {selected?.exists ? (
            <div style={styles.viewerWrap}>
              <div style={styles.viewerToolbar}>
                <span style={styles.muted}>{selected.description}</span>
                <div style={styles.pager}>
                  <button
                    className="secondary-btn"
                    type="button"
                    disabled={page <= 1}
                    onClick={() => setPage((value) => Math.max(1, value - 1))}
                  >
                    Previous
                  </button>
                  <span style={styles.pageLabel}>
                    {page} / {selected.page_count}
                  </span>
                  <button
                    className="secondary-btn"
                    type="button"
                    disabled={page >= selected.page_count}
                    onClick={() => setPage((value) => Math.min(selected.page_count, value + 1))}
                  >
                    Next
                  </button>
                </div>
              </div>
              <img
                title={selected.title}
                src={techniquePdfUrl(`/techniques/pdfs/${selected.id}/pages/${page}`)}
                alt={`${selected.title} page ${page}`}
                style={styles.viewer}
              />
            </div>
          ) : (
            <div style={styles.muted}>Select an available PDF.</div>
          )}
        </SectionCard>
      </div>
    </>
  );
}

function formatSize(size: number) {
  if (!size) return "0 KB";
  if (size > 1024 * 1024) return `${(size / 1024 / 1024).toFixed(1)} MB`;
  return `${Math.round(size / 1024)} KB`;
}

const styles: Record<string, React.CSSProperties> = {
  layout: {
    display: "grid",
    gridTemplateColumns: "minmax(240px, 320px) minmax(0, 1fr)",
    gap: 20,
    alignItems: "start",
  },
  sourceList: {
    display: "grid",
    gap: 10,
  },
  sourceButton: {
    display: "grid",
    gap: 6,
    textAlign: "left",
    padding: 12,
    borderRadius: 8,
    border: "1px solid #d1d5db",
    background: "#ffffff",
    color: "#111827",
  },
  viewerWrap: {
    display: "grid",
    gap: 12,
  },
  viewerToolbar: {
    display: "flex",
    justifyContent: "space-between",
    gap: 12,
    alignItems: "center",
    flexWrap: "wrap",
  },
  viewer: {
    width: "100%",
    maxHeight: "78vh",
    objectFit: "contain",
    border: "1px solid #d1d5db",
    borderRadius: 8,
    background: "#ffffff",
  },
  pager: {
    display: "flex",
    gap: 8,
    alignItems: "center",
    flexWrap: "wrap",
  },
  pageLabel: {
    minWidth: 72,
    textAlign: "center",
    color: "#374151",
    fontWeight: 700,
  },
  muted: {
    color: "#6b7280",
  },
  error: {
    padding: 12,
    marginBottom: 20,
    borderRadius: 8,
    background: "#fee2e2",
    color: "#991b1b",
    border: "1px solid #fecaca",
  },
};
