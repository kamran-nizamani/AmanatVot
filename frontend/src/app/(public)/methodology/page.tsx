import { Card } from "@/components/ui/card";

export default function Page() {
  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-bold text-white">Research Methodology</h1>
      <Card>
        <p className="text-sm text-slate-300">Comparative evaluation across Baseline A (face login), System B (unbatched blind credentials), and System C (privacy-aware batched blind credentials).</p>
      </Card>
    </div>
  );
}
