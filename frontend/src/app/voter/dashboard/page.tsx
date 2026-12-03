import { Card } from "@/components/ui/card";

export default function Page() {
  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-bold text-white">Voter Dashboard</h1>
      <Card>
        <p className="text-sm text-slate-300">Track enrollment status, biometric/fallback clearance, active elections, and receipt verification.</p>
      </Card>
    </div>
  );
}
