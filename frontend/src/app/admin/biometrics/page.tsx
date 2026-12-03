import { Card } from "@/components/ui/card";

export default function Page() {
  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-bold text-white">Biometric & PAD Statistics</h1>
      <Card>
        <p className="text-sm text-slate-300">Aggregate acceptance, PAD rejection, and fallback approval counts (no raw facial data).</p>
      </Card>
    </div>
  );
}
