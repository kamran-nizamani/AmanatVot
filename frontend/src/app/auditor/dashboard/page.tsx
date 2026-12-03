import { Card } from "@/components/ui/card";

export default function Page() {
  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-bold text-white">Auditor Integrity Dashboard</h1>
      <Card>
        <p className="text-sm text-slate-300">Inspect published Ed25519-signed Merkle checkpoints and run independent verification.</p>
      </Card>
    </div>
  );
}
