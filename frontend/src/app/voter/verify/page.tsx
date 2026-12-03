import { Card } from "@/components/ui/card";

export default function Page() {
  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-bold text-white">Biometric Verification</h1>
      <Card>
        <p className="text-sm text-slate-300">Verify live facial presentation against encrypted template with attempt throttling and accessible fallback option.</p>
      </Card>
    </div>
  );
}
