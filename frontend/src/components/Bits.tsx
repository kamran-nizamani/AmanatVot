import React from "react";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";

export function PageHeader({ title, subtitle }: { title: string; subtitle?: string }) {
  return (
    <div className="mb-6">
      <h1 className="text-2xl font-bold tracking-tight text-white">{title}</h1>
      {subtitle && <p className="mt-1 max-w-3xl text-sm text-slate-400">{subtitle}</p>}
    </div>
  );
}
export function State({ loading, error, children }: { loading?: boolean; error?: string | null; children: React.ReactNode }) {
  if (error) return <Alert tone="error">{error}</Alert>;
  if (loading) return <p className="text-sm text-slate-400">Loading…</p>;
  return <>{children}</>;
}
export const statusTone = (s: string) => (s === "open" ? "good" : s === "draft" ? "neutral" : s === "closed" ? "warn" : "info") as "good" | "neutral" | "warn" | "info";
export const StatusBadge = ({ status }: { status: string }) => <Badge tone={statusTone(status)}>{status}</Badge>;
export const short = (h: string, n = 10) => (h.length > n * 2 + 1 ? `${h.slice(0, n)}…${h.slice(-n)}` : h);
export function DataSource({ source, note }: { source: string; note?: string }) {
  const synthetic = /synthetic|simulated/.test(source);
  return (
    <Alert tone={synthetic ? "warn" : "info"} title={synthetic ? `Simulated / synthetic data (${source})` : `Measured data (${source})`}>
      {note}
    </Alert>
  );
}
