import { Card } from "@/components/ui/card";

export default function Page() {
  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-bold text-white">Tampering Detection Report</h1>
      <Card>
        <p className="text-sm text-slate-300">Verify detection of modified, deleted, or reordered commitment records.</p>
      </Card>
    </div>
  );
}
