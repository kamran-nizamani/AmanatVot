"use client";
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import c from "@/data/results/concurrency_latency_results.json";
import m from "@/data/results/merkle_tamper_results.json";
import { Card } from "@/components/ui/card";
import { Alert } from "@/components/ui/alert";
import { Table, Td } from "@/components/ui/table";
import { DataSource, PageHeader } from "@/components/Bits";

export default function Page() {
  const rows = [{ op: "Token verify", p50: c.token_verify_latency_ms.p50, p95: c.token_verify_latency_ms.p95 }, { op: "Ballot submit", p50: c.ballot_submit_latency_ms.p50, p95: c.ballot_submit_latency_ms.p95 }];
  const d = c.concurrent_duplicate_attack;
  return (
    <>
      <PageHeader title="Concurrency benchmarks" />
      <div className="space-y-4">
        <DataSource source={c.data_source} note={`${c.ballots_submitted} sequential ballots against an in-process API and a local PostgreSQL. Not a load test and not Neon.`} />
        <Card title="Latency (ms)"><div className="h-64"><ResponsiveContainer width="100%" height="100%"><BarChart data={rows}><CartesianGrid stroke="#1e293b" /><XAxis dataKey="op" stroke="#94a3b8" /><YAxis stroke="#94a3b8" /><Tooltip contentStyle={{ background: "#0f172a", border: "1px solid #334155" }} /><Legend /><Bar dataKey="p50" fill="#10b981" /><Bar dataKey="p95" fill="#f59e0b" /></BarChart></ResponsiveContainer></div></Card>
        <Card title="Concurrent duplicate-vote attempt"><Table head={["Parallel threads", "Accepted", "Rejected", "Extra accepted"]}><tr><Td>{d.parallel_threads}</Td><Td>{d.accepted_votes}</Td><Td>{d.rejected_duplicates}</Td><Td>{(d.duplicate_acceptance_rate * 100).toFixed(1)}%</Td></tr></Table></Card>
        <Card title="Merkle tamper detection"><DataSource source={m.data_source} /><p className="mt-3 text-sm text-slate-300">Modification {(m.modification_detection_rate * 100).toFixed(0)}% ({m.trials.modification} trials), deletion {(m.deletion_detection_rate * 100).toFixed(0)}% ({m.trials.deletion}), reordering {(m.reordering_detection_rate * 100).toFixed(0)}% ({m.trials.reordering}).</p></Card>
        <Alert tone="info">User-experience scores are not measured yet and are intentionally not shown.</Alert>
      </div>
    </>
  );
}
