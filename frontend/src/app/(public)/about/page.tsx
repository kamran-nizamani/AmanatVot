import { Card } from "@/components/ui/card";

export default function Page() {
  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-bold text-white">About AmanatVote</h1>
      <Card>
        <p className="text-sm text-slate-300">Research-driven campus electronic voting prototype integrating heuristic multi-cue biometric PAD, Blind RSA credentials, batched ballot separation, and Merkle auditability.</p>
      </Card>
    </div>
  );
}
