import { Card } from "@/components/ui/card";

export default function Page() {
  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-bold text-white">Merkle Root Verification</h1>
      <Card>
        <p className="text-sm text-slate-300">Verify Ed25519 signatures on every batch Merkle root.</p>
      </Card>
    </div>
  );
}
