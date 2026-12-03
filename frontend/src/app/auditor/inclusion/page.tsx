import { Card } from "@/components/ui/card";

export default function Page() {
  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-bold text-white">Ballot Inclusion Verification</h1>
      <Card>
        <p className="text-sm text-slate-300">Independently verify any ballot commitment's Merkle proof.</p>
      </Card>
    </div>
  );
}
