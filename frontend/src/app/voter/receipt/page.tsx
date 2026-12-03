import { Card } from "@/components/ui/card";

export default function Page() {
  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-bold text-white">Receipt Inclusion Verification</h1>
      <Card>
        <p className="text-sm text-slate-300">Fetch and verify your Merkle inclusion proof against the published Ed25519-signed batch checkpoint.</p>
      </Card>
    </div>
  );
}
