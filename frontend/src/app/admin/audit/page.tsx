import { Card } from "@/components/ui/card";

export default function Page() {
  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-bold text-white">Administrative Audit Log</h1>
      <Card>
        <p className="text-sm text-slate-300">Append-only operational audit events strictly free of biometric PII.</p>
      </Card>
    </div>
  );
}
