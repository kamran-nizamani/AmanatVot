import { Card } from "@/components/ui/card";

export default function Page() {
  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-bold text-white">Biometric Face Enrollment</h1>
      <Card>
        <p className="text-sm text-slate-300">Capture live frames for quality gating, multi-cue PAD, and AES-256-GCM encrypted embedding storage. Raw images are never retained.</p>
      </Card>
    </div>
  );
}
