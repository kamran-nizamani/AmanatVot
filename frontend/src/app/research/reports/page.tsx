"use client";
import { useEffect, useState } from "react";
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid } from "recharts";
import { Card } from "@/components/ui/card";

export default function ResearchReportsPage() {
  const [data, setData] = useState<any>(null);
  useEffect(() => {
    fetch("/data/combined_summary.json").then((r) => r.json()).then(setData).catch(() => {});
  }, []);

  if (!data) return <p className="text-slate-400">Loading measured experimental benchmark results...</p>;

  const tp = data.timing_privacy_results;
  const privacyChart = [
    { system: "A: Face Login", linkage: +(tp.system_A_baseline_face_login_linkage * 100).toFixed(2) },
    { system: "B: Blind Unbatched", linkage: +(tp.system_B_blind_unbatched_linkage * 100).toFixed(2) },
    { system: "C: Batched (B=5)", linkage: +(tp.system_C_blind_batched.batch_size_5.mean_linkage_rate * 100).toFixed(2) },
    { system: "C: Batched (B=10)", linkage: +(tp.system_C_blind_batched.batch_size_10.mean_linkage_rate * 100).toFixed(2) },
    { system: "C: Batched (B=20)", linkage: +(tp.system_C_blind_batched.batch_size_20.mean_linkage_rate * 100).toFixed(2) },
  ];

  const bio = data.biometric_pad_results;
  const conc = data.concurrency_latency_results;
  const tamper = data.merkle_tamper_results;

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold text-white">Reproducible Experimental Reports</h1>
      <p className="text-sm text-amber-300">All figures below are loaded directly from measured runs in <code>experiments/results/combined_summary.json</code>. Synthetic/procedural datasets are explicitly labeled.</p>
      <Card title="Timing-Correlation Linkage Attack Success (%) — Lower Is Better">
        <div className="h-72 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={privacyChart}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
              <XAxis dataKey="system" stroke="#94a3b8" fontSize={12} />
              <YAxis stroke="#94a3b8" unit="%" />
              <Tooltip contentStyle={{ backgroundColor: "#0f172a", borderColor: "#334155" }} />
              <Bar dataKey="linkage" fill="#10b981" radius={[6, 6, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </Card>
      <div className="grid gap-4 md:grid-cols-3">
        <Card title="Biometric & PAD (Synthetic)">
          <ul className="space-y-1 text-sm text-slate-300">
            <li>EER: <strong>{(bio.EER * 100).toFixed(2)}%</strong></li>
            <li>BPCER: <strong>{(bio.BPCER * 100).toFixed(2)}%</strong></li>
            <li>APCER (Worst-case): <strong>{(bio.APCER_worst_case * 100).toFixed(2)}%</strong></li>
            <li>Backend: <code>{bio.embedding_backend}</code></li>
          </ul>
        </Card>
        <Card title="Concurrency & Latency (Live FastAPI)">
          <ul className="space-y-1 text-sm text-slate-300">
            <li>Token Verify P50 / P95: <strong>{conc.token_verify_latency_ms.p50} / {conc.token_verify_latency_ms.p95} ms</strong></li>
            <li>Ballot Submit P50 / P95: <strong>{conc.ballot_submit_latency_ms.p50} / {conc.ballot_submit_latency_ms.p95} ms</strong></li>
            <li>Concurrent Duplicate Accepted: <strong>{conc.concurrent_duplicate_attack.duplicate_acceptance_rate * 100}%</strong></li>
          </ul>
        </Card>
        <Card title="Merkle Tamper Detection">
          <ul className="space-y-1 text-sm text-slate-300">
            <li>Modification Detection: <strong>{tamper.modification_detection_rate * 100}%</strong></li>
            <li>Deletion Detection: <strong>{tamper.deletion_detection_rate * 100}%</strong></li>
            <li>Reordering Detection: <strong>{tamper.reordering_detection_rate * 100}%</strong></li>
          </ul>
        </Card>
      </div>
    </div>
  );
}
