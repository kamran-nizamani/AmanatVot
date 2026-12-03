import { Card } from "@/components/ui/card";

export default function Page() {
  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-bold text-white">Vote Confirmation</h1>
      <Card>
        <p className="text-sm text-slate-300">Displays your anonymous ballot commitment receipt (never reveals candidate selection).</p>
      </Card>
    </div>
  );
}
