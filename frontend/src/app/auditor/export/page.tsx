import { Card } from "@/components/ui/card";

export default function Page() {
  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-bold text-white">Audit Bundle Export</h1>
      <Card>
        <p className="text-sm text-slate-300">Download machine-readable JSON election integrity bundle for offline verification via auditor/verify_election.py.</p>
      </Card>
    </div>
  );
}
