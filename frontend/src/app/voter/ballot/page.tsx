import { Card } from "@/components/ui/card";

export default function Page() {
  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-bold text-white">Anonymous Voting Ballot</h1>
      <Card>
        <p className="text-sm text-slate-300">Submit encrypted candidate selection with unblinded credential over an identity-header-free request.</p>
      </Card>
    </div>
  );
}
