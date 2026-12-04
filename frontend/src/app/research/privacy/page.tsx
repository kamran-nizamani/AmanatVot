"use client";
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import p from "@/data/results/timing_privacy_results.json";
import { Card } from "@/components/ui/card";
import { Table, Td } from "@/components/ui/table";
import { DataSource, PageHeader } from "@/components/Bits";

export default function Page() {
  const rows = Object.values(p.system_C_blind_batched).map((b) => ({ batch: `B=${b.anonymity_set_size}`, measured: b.mean_linkage_rate, theoretical: b.theoretical_1_over_B }));
  return (
    <>
      <PageHeader title="Privacy leakage experiments" subtitle="Effect of batch size on timing linkage." />
      <div className="space-y-4">
        <DataSource source={p.data_source} />
        <Card title="Measured linkage vs the 1/B ideal">
          <div className="h-72"><ResponsiveContainer width="100%" height="100%"><BarChart data={rows}><CartesianGrid stroke="#1e293b" /><XAxis dataKey="batch" stroke="#94a3b8" /><YAxis domain={[0, 0.3]} stroke="#94a3b8" /><Tooltip contentStyle={{ background: "#0f172a", border: "1px solid #334155" }} /><Legend /><Bar dataKey="measured" fill="#38bdf8" /><Bar dataKey="theoretical" fill="#64748b" /></BarChart></ResponsiveContainer></div>
        </Card>
        <Table head={["Batch size", "Mean linkage", "1/B", "Anonymity set"]}>{Object.entries(p.system_C_blind_batched).map(([k, b]) => <tr key={k}><Td>{k.replace("batch_size_", "")}</Td><Td>{(b.mean_linkage_rate * 100).toFixed(2)}%</Td><Td>{(b.theoretical_1_over_B * 100).toFixed(1)}%</Td><Td>{b.anonymity_set_size}</Td></tr>)}</Table>
        <p className="text-xs text-slate-500">Cost of larger batches: ballots are sealed (and receipts verifiable) later, and a quiet election may never fill a batch, so an admin must seal it manually.</p>
      </div>
    </>
  );
}
