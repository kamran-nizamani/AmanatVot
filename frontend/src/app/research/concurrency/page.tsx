import { Card } from "@/components/ui/card";

export default function Page() {
  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-bold text-white">Concurrency & Latency Benchmarks</h1>
      <Card>
        <p className="text-sm text-slate-300">P50/P95 verification and submission latencies plus parallel double-vote race stress results.</p>
      </Card>
    </div>
  );
}
