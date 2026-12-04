"use client";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import p from "@/data/results/timing_privacy_results.json";
import { Card } from "@/components/ui/card";
import { Alert } from "@/components/ui/alert";
import { DataSource, PageHeader } from "@/components/Bits";

export default function Page() {
  const rows = [
    { system: "A: face login, linked records", linkage: p.system_A_baseline_face_login_linkage },
    { system: "B: blind credential, no batching", linkage: p.system_B_blind_unbatched_linkage },
    { system: "C: blind + batch of 5", linkage: p.system_C_blind_batched.batch_size_5.mean_linkage_rate },
    { system: "C: blind + batch of 20", linkage: p.system_C_blind_batched.batch_size_20.mean_linkage_rate },
  ];
  return (
    <>
      <PageHeader title="Baseline comparison" subtitle="How often a timing-only observer can link an identity event to its ballot." />
      <div className="space-y-4">
        <DataSource source={p.data_source} note={`${p.trials} trials × ${p.n_voters_per_trial} voters, mean inter-arrival ${p.mean_inter_arrival_sec}s.`} />
        <Card title="Timing-correlation linkage success (lower is better)">
          <div className="h-80"><ResponsiveContainer width="100%" height="100%"><BarChart data={rows} layout="vertical" margin={{ left: 40 }}><CartesianGrid stroke="#1e293b" /><XAxis type="number" domain={[0, 1]} stroke="#94a3b8" /><YAxis type="category" dataKey="system" width={230} stroke="#94a3b8" /><Tooltip contentStyle={{ background: "#0f172a", border: "1px solid #334155" }} /><Bar dataKey="linkage" fill="#f59e0b" /></BarChart></ResponsiveContainer></div>
        </Card>
        <Alert tone="warn" title="Scope">{p.limitations} A colluding identity and ballot service, or an observer of IP addresses, defeats these protections; this is not network anonymity.</Alert>
      </div>
    </>
  );
}
