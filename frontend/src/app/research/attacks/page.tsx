"use client";
import r from "@/data/results/biometric_pad_results.json";
import { Card } from "@/components/ui/card";
import { Alert } from "@/components/ui/alert";
import { Table, Td } from "@/components/ui/table";
import { DataSource, PageHeader } from "@/components/Bits";

export default function Page() {
  return (
    <>
      <PageHeader title="Attack simulation" subtitle="Presentation-attack results. These are simulated attacks, kept separate from any real biometric experiment." />
      <div className="space-y-4">
        <DataSource source={r.data_source} note="Attack images are generated procedurally (print-like texture, screen moiré and glare)." />
        <Card title="APCER by attack type"><Table head={["Attack", "APCER (attack accepted)"]}>{Object.entries(r.APCER_by_attack).map(([k, v]) => <tr key={k}><Td>{k.replace("_", " ")}</Td><Td>{(v * 100).toFixed(1)}%</Td></tr>)}</Table></Card>
        <Alert tone="info">Not yet evaluated: replay of real video, 3D masks, adversarial examples and deepfake injection. The server-side liveness cue (frame-to-frame motion) can be defeated by replaying a moving video, so face checks should be backed by the manual-review path.</Alert>
      </div>
    </>
  );
}
