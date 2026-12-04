"use client";
import { useState } from "react";
import { RequireRole } from "@/lib/auth";
import { useBundle } from "@/lib/useBundle";
import { verifyBundle, type AuditReport } from "@/lib/auditor";
import type { Bundle } from "@/lib/api";
import { ElectionPicker } from "@/components/ElectionPicker";
import { Card } from "@/components/ui/card";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { PageHeader, State } from "@/components/Bits";

type Kind = "modify" | "delete" | "reorder";
function tamper(b: Bundle, kind: Kind): Bundle | null {
  const c: Bundle = structuredClone(b);
  const batch = c.checkpoints.find((cp) => cp.leaf_count >= 2);
  if (!batch) return null;
  const rows = c.commitments.filter((r) => r.batch_id === batch.batch_id).sort((x, y) => x.leaf_index - y.leaf_index);
  if (kind === "modify") rows[0].commitment_hash = "f".repeat(64);
  if (kind === "delete") c.commitments = c.commitments.filter((r) => r !== rows[rows.length - 1]);
  if (kind === "reorder") { const t = rows[0].commitment_hash; rows[0].commitment_hash = rows[1].commitment_hash; rows[1].commitment_hash = t; }
  return c;
}
function Body() {
  const [eid, setEid] = useState("");
  const q = useBundle(eid);
  const [out, setOut] = useState<{ kind: Kind; r: AuditReport } | null>(null);
  const [none, setNone] = useState(false);
  async function run(kind: Kind) {
    setNone(false);
    const t = q.data ? tamper(q.data.bundle, kind) : null;
    if (!t) { setNone(true); return; }
    setOut({ kind, r: await verifyBundle(t) });
  }
  return (
    <div className="space-y-4">
      <ElectionPicker value={eid} onChange={(v) => { setEid(v); setOut(null); }} />
      <State loading={q.loading} error={q.error}>
        <Card title="Tamper-detection demonstration" description="Applies a change to a local copy of the exported log, never to the server, then runs the same verifier. A real audit should detect every case.">
          <div className="flex flex-wrap gap-2">{(["modify", "delete", "reorder"] as Kind[]).map((k) => <Button key={k} variant="secondary" onClick={() => run(k)}>{k === "modify" ? "Modify a commitment" : k === "delete" ? "Delete a commitment" : "Swap two commitments"}</Button>)}</div>
        </Card>
        {none && <Alert tone="warn">Needs a sealed batch with at least two ballots.</Alert>}
        {out && (
          <Alert tone={out.r.integrity_passed ? "error" : "success"} title={out.r.integrity_passed ? "NOT detected" : "Tampering detected"}>
            {out.r.integrity_passed ? "The verifier passed a tampered log. This is a defect." : out.r.errors.join(" · ")}
          </Alert>
        )}
        <p className="text-xs text-slate-500">Large-scale detection rates are in the Research section (simulated trials).</p>
      </State>
    </div>
  );
}
export default function Page() {
  return (<><PageHeader title="Tampering detection report" /><RequireRole roles={["auditor", "admin"]}>{() => <Body />}</RequireRole></>);
}
