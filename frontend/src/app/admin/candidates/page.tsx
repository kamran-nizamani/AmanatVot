import { Card } from "@/components/ui/card";

export default function Page() {
  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-bold text-white">Candidate Management</h1>
      <Card>
        <p className="text-sm text-slate-300">Register and order candidates for draft elections.</p>
      </Card>
    </div>
  );
}
