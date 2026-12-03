import { Card } from "@/components/ui/card";

export default function Page() {
  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-bold text-white">Election Manifest</h1>
      <Card>
        <p className="text-sm text-slate-300">Inspect anonymized ballot manifest and unique nullifier counts.</p>
      </Card>
    </div>
  );
}
