"use client";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import r from "@/data/results/biometric_pad_results.json";
import { Card } from "@/components/ui/card";
import { Alert } from "@/components/ui/alert";
import { Table, Td } from "@/components/ui/table";
import { DataSource, PageHeader } from "@/components/Bits";

export default function Page() {
  const rows = [
    { metric: "FAR", value: r.FAR_at_calibrated_threshold }, { metric: "FRR", value: r.FRR_at_calibrated_threshold },
    { metric: "EER", value: r.EER }, { metric: "BPCER", value: r.BPCER ?? 0 }, { metric: "APCER (worst)", value: r.APCER_worst_case ?? 0 },
    { metric: "Face-detector miss (bona fide)", value: r.bona_fide_face_detection_failure_rate },
  ];
  return (
    <>
      <PageHeader title="Biometric performance" subtitle="Recorded output of experiments/biometric/run_biometric_pad_eval.py." />
      <div className="space-y-4">
        <DataSource source={r.data_source} note={r.disclaimer} />
        <Card title="Error rates at the calibrated threshold" description={`${r.identities} synthetic identities, ${r.genuine_pairs} genuine and ${r.impostor_pairs} impostor pairs (identities the detector missed are excluded), detector ${r.face_detector}, embedding ${r.embedding_backend}, threshold ${r.calibrated_threshold}. PAD error rates are measured on ${r.samples.bona_fide_reaching_pad} of ${r.samples.bona_fide} bona fide samples that reached PAD.`}>
          <div className="h-72"><ResponsiveContainer width="100%" height="100%"><BarChart data={rows}><CartesianGrid stroke="#1e293b" /><XAxis dataKey="metric" stroke="#94a3b8" /><YAxis stroke="#94a3b8" domain={[0, 1]} /><Tooltip contentStyle={{ background: "#0f172a", border: "1px solid #334155" }} /><Bar dataKey="value" fill="#10b981" /></BarChart></ResponsiveContainer></div>
        </Card>
        <Table head={["Metric", "Value"]}>{rows.map((x) => <tr key={x.metric}><Td>{x.metric}</Td><Td>{(x.value * 100).toFixed(2)}%</Td></tr>)}</Table>
        <Alert tone="warn" title="Do not read these as real-world accuracy">Procedurally drawn faces and spoofs are far easier than people and real attacks. A rate of 0 here shows only that the pipeline separates these synthetic cases. Real FAR/FRR/APCER/BPCER need a labelled human and spoof dataset and validated ArcFace weights, which this prototype has not yet been evaluated on.</Alert>
      </div>
    </>
  );
}
