import { Card } from "@/components/ui/card";

export default function Page() {
  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-bold text-white">Election Lifecycle Management</h1>
      <Card>
        <p className="text-sm text-slate-300">Open polls, close polls, flush final batches, and authorize post-close tally decryption.</p>
      </Card>
    </div>
  );
}
