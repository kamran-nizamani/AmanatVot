import { Card } from "@/components/ui/card";

export default function Page() {
  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-bold text-white">Attack Simulation</h1>
      <Card>
        <p className="text-sm text-slate-300">Replay, printed-photo, screen-Moire, timing-correlation, and concurrent double-vote simulations.</p>
      </Card>
    </div>
  );
}
