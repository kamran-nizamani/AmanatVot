"use client";
import bio from "@/data/results/biometric_pad_results.json";
import priv from "@/data/results/timing_privacy_results.json";
import conc from "@/data/results/concurrency_latency_results.json";
import mer from "@/data/results/merkle_tamper_results.json";
import Link from "next/link";
import { Card } from "@/components/ui/card";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { PageHeader } from "@/components/Bits";

const reports = [
  { name: "Biometric and PAD", href: "/research/biometrics", data: bio, file: "biometric_pad_results.json" },
  { name: "Timing-correlation privacy", href: "/research/privacy", data: priv, file: "timing_privacy_results.json" },
  { name: "Concurrency and latency", href: "/research/concurrency", data: conc, file: "concurrency_latency_results.json" },
  { name: "Merkle tamper detection", href: "/research/concurrency", data: mer, file: "merkle_tamper_results.json" },
];
function save(name: string, data: unknown) {
  const url = URL.createObjectURL(new Blob([JSON.stringify(data, null, 2)], { type: "application/json" }));
  const a = document.createElement("a"); a.href = url; a.download = name; a.click(); URL.revokeObjectURL(url);
}
export default function Page() {
  return (
    <>
      <PageHeader title="Experimental reports" subtitle="Every figure on the research pages comes from these files, produced by the scripts under experiments/. Re-run with python experiments/run_all.py." />
      <div className="space-y-4">
        {reports.map((r) => (
          <Card key={r.file}>
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div><h3 className="font-semibold text-white">{r.name}</h3><p className="text-xs text-slate-400">{r.file}</p></div>
              <div className="flex items-center gap-3"><Badge tone={/synthetic|simulated/.test(r.data.data_source) ? "warn" : "info"}>{r.data.data_source}</Badge><Link href={r.href} className="text-sm text-emerald-400 hover:underline">View</Link><Button variant="secondary" className="px-3 py-1" onClick={() => save(r.file, r.data)}>JSON</Button></div>
            </div>
          </Card>
        ))}
        <Alert tone="warn" title="Not yet done">Evaluation on a real face/spoof dataset with validated ArcFace weights, user-experience scores, and benchmarks on the deployed Neon database.</Alert>
      </div>
    </>
  );
}
