import { Card } from "@/components/ui/card";

export default function Page() {
  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-bold text-white">Liveness & PAD Challenge</h1>
      <Card>
        <p className="text-sm text-slate-300">Two-frame micro-motion and frequency-domain anti-spoofing verification against printed photos and screen replays.</p>
      </Card>
    </div>
  );
}
