import { Card } from "@/components/ui/card";

export default function Page() {
  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-bold text-white">Biometric Performance Analytics</h1>
      <Card>
        <p className="text-sm text-slate-300">FAR, FRR, EER, APCER, and BPCER calibration curves and operating thresholds.</p>
      </Card>
    </div>
  );
}
