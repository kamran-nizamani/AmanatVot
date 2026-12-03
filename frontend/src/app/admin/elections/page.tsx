import { Card } from "@/components/ui/card";

export default function Page() {
  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-bold text-white">Election Configuration</h1>
      <Card>
        <p className="text-sm text-slate-300">Create elections with configurable batch sizes, batch windows, and dedicated Blind RSA + Tally RSA-OAEP keypairs.</p>
      </Card>
    </div>
  );
}
