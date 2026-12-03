import { Card } from "@/components/ui/card";

export default function Page() {
  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-bold text-white">Privacy Leakage Experiments</h1>
      <Card>
        <p className="text-sm text-slate-300">Timing-correlation linkage evaluation across batch sizes B=5, B=10, and B=20.</p>
      </Card>
    </div>
  );
}
