import { Card } from "@/components/ui/card";

export default function Page() {
  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-bold text-white">Aggregate Election Results</h1>
      <Card>
        <p className="text-sm text-slate-300">Published aggregate candidate tallies after authorized post-close decryption.</p>
      </Card>
    </div>
  );
}
