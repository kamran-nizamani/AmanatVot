import { Card } from "@/components/ui/card";

export default function Page() {
  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-bold text-white">Baseline Comparison</h1>
      <Card>
        <p className="text-sm text-slate-300">Empirical comparison of Baseline A (face-login), System B (unbatched blind), and System C (batched blind).</p>
      </Card>
    </div>
  );
}
