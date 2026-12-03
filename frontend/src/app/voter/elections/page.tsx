import { Card } from "@/components/ui/card";

export default function Page() {
  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-bold text-white">Available Elections</h1>
      <Card>
        <p className="text-sm text-slate-300">View open campus elections and eligibility status.</p>
      </Card>
    </div>
  );
}
