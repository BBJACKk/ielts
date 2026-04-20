"use client";

import { useEffect, useState } from "react";
import PageTitle from "@/components/PageTitle";
import SectionCard from "@/components/SectionCard";
import { createUser, getAllUsers } from "@/services/users";
import Link from "next/link";

interface UserItem {
  id: number;
  name: string;
  email: string;
  target_band?: string;
  weekly_study_hours?: number;
}

export default function UsersPage() {
  const [form, setForm] = useState({
    name: "",
    email: "",
    target_band: "6.5",
    weekly_study_hours: 10,
  });

  const [users, setUsers] = useState<UserItem[]>([]);
  const [loading, setLoading] = useState(false);
  const [loadingUsers, setLoadingUsers] = useState(false);
  const [error, setError] = useState("");

  async function loadUsers() {
    setLoadingUsers(true);
    setError("");

    try {
      const data = await getAllUsers();
      setUsers(data);
    } catch {
      setError("Unable to load users. Please check that the backend API is running.");
    } finally {
      setLoadingUsers(false);
    }
  }

  useEffect(() => {
    void loadUsers();
  }, []);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setLoading(true);
    setError("");

    try {
      await createUser(form);
      setForm({
        name: "",
        email: "",
        target_band: "6.5",
        weekly_study_hours: 10,
      });
      await loadUsers();
    } catch {
      setError("Unable to create user. Please check the backend API and email value.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <>
      <PageTitle title="Users" subtitle="Create and manage learners." />

      {error ? <div style={errorStyle}>{error}</div> : null}

      <SectionCard title="Create User">
        <form onSubmit={handleSubmit} style={{ display: "grid", gap: 12 }}>
          <input
            placeholder="Name"
            value={form.name}
            onChange={(e) => setForm({ ...form, name: e.target.value })}
            style={inputStyle}
          />
          <input
            placeholder="Email"
            value={form.email}
            onChange={(e) => setForm({ ...form, email: e.target.value })}
            style={inputStyle}
          />
          <input
            placeholder="Target Band"
            value={form.target_band}
            onChange={(e) => setForm({ ...form, target_band: e.target.value })}
            style={inputStyle}
          />
          <input
            type="number"
            placeholder="Weekly Study Hours"
            value={form.weekly_study_hours}
            onChange={(e) =>
              setForm({ ...form, weekly_study_hours: Number(e.target.value) })
            }
            style={inputStyle}
          />
          <button type="submit" style={btnStyle} disabled={loading}>
            {loading ? "Creating..." : "Create User"}
          </button>
        </form>
      </SectionCard>

      <SectionCard title="User List">
        <div style={{ display: "grid", gap: 12 }}>
          {loadingUsers ? <div style={{ color: "#6b7280" }}>Loading users...</div> : null}
          {!loadingUsers && users.length === 0 ? (
            <div style={{ color: "#6b7280" }}>No users found.</div>
          ) : null}
          {users.map((user) => (
            <div key={user.id} style={userCardStyle}>
              <div>
                <strong>{user.name}</strong>
                <div>{user.email}</div>
                <div>Target Band: {user.target_band || "-"}</div>
              </div>
              <Link href={`/dashboard/${user.id}`}>
                <button style={btnStyle}>Open Dashboard</button>
              </Link>
            </div>
          ))}
        </div>
      </SectionCard>
    </>
  );
}

const inputStyle: React.CSSProperties = {
  padding: 12,
  borderRadius: 12,
  border: "1px solid #d1d5db",
  background: "#fff",
};

const btnStyle: React.CSSProperties = {
  padding: "12px 16px",
  borderRadius: 12,
  border: "1px solid #d1d5db",
  background: "#111827",
  color: "#fff",
};

const userCardStyle: React.CSSProperties = {
  display: "flex",
  justifyContent: "space-between",
  alignItems: "center",
  border: "1px solid #e5e7eb",
  borderRadius: 14,
  padding: 16,
  background: "#fff",
};

const errorStyle: React.CSSProperties = {
  padding: 12,
  marginBottom: 20,
  borderRadius: 8,
  background: "#fee2e2",
  color: "#991b1b",
  border: "1px solid #fecaca",
};
