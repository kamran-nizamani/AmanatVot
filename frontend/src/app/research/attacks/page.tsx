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
        <Card title="What stopped each attack" description="Three separate numbers, so a frame rejected by the face detector is not credited to presentation-attack detection.">
          <Table head={["Attack", "Rejected by face detector", "Reached PAD", "APCER (PAD only)", "Accepted end to end"]}>
            {Object.keys(r.APCER_by_attack).map((k) => {
              const key = k as keyof typeof r.APCER_by_attack;
              const reached = r.samples[`${k}_reaching_pad` as keyof typeof r.samples] as number;
              const apcer = r.APCER_by_attack[key];
              return <tr key={k}><Td>{k.replace("_", " ")}</Td><Td>{(r.attack_rejected_by_face_detector[key] * 100).toFixed(0)}%</Td><Td>{reached} of {r.identities}</Td><Td>{apcer === null ? "n/a" : `${(apcer * 100).toFixed(1)}%`}</Td><Td>{(r.attack_accepted_end_to_end[key] * 100).toFixed(1)}%</Td></tr>;
            })}
          </Table>
        </Card>
        <Alert tone="warn" title="Small, synthetic samples">Each attack has about 25 samples and the spoofs are procedurally generated, so a 0% APCER here is not evidence the system resists real attacks.</Alert>
        <Alert tone="info">Not yet evaluated: replay of real video, 3D masks, adversarial examples and deepfake injection. The server-side liveness cue (frame-to-frame motion) can be defeated by replaying a moving video, so face checks should be backed by the manual-review path.</Alert>
      </div>
    </>
  );
}
