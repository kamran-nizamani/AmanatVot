"use client";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { RequireRole } from "@/lib/auth";
import { api } from "@/lib/api";
import { useAsync } from "@/lib/useAsync";
import { Card } from "@/components/ui/card";
import { PageHeader, State } from "@/components/Bits";

function Body({ token }: { token: string }) {
  const q = useAsync(() => api.stats(token), [token]);
  const rows = Object.entries(q.data?.decisions ?? {}).map(([decision, count]) => ({ decision, count }));
  return (
    <State loading={q.loading} error={q.error}>
      <Card title="Live verification decisions" description="Counts from this deployment's verification log. These are operational counts, not FAR/FRR; see Research for accuracy experiments.">
        {rows.length === 0 ? <p className="text-sm text-slate-400">No verification attempts logged yet.</p> : (
          <div className="h-72"><ResponsiveContainer width="100%" height="100%"><BarChart data={rows}><CartesianGrid stroke="#1e293b" /><XAxis dataKey="decision" stroke="#94a3b8" /><YAxis allowDecimals={false} stroke="#94a3b8" /><Tooltip contentStyle={{ background: "#0f172a", border: "1px solid #334155" }} /><Bar dataKey="count" fill="#38bdf8" /></BarChart></ResponsiveContainer></div>
        )}
      </Card>
    </State>
  );
}
export default function Page() {
  return (<><PageHeader title="Biometric verification statistics" /><RequireRole roles={["admin", "auditor", "researcher"]}>{(s) => <Body token={s.token} />}</RequireRole></>);
}
