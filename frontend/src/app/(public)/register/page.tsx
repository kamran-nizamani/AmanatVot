import { Card } from "@/components/ui/card";

export default function Page() {
  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-bold text-white">Voter Registration</h1>
      <Card>
        <p className="text-sm text-slate-300">Register a campus voter account prior to biometric enrollment or accessible manual-review clearance.</p>
      </Card>
    </div>
  );
}
