"use client";
import { useState } from "react";
import { RequireRole } from "@/lib/auth";
import { useBundle } from "@/lib/useBundle";
import { ElectionPicker } from "@/components/ElectionPicker";
import { Card } from "@/components/ui/card";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Table, Td } from "@/components/ui/table";
import { PageHeader, State, short } from "@/components/Bits";

function Body() {
  const [eid, setEid] = useState("");
  const q = useBundle(eid);
  const r = q.data?.report;
  return (
    <div className="space-y-4">
      <ElectionPicker value={eid} onChange={setEid} />
      <State loading={q.loading} error={q.error}>
        {r && (
          <>
            <Alert tone={r.integrity_passed ? "success" : "error"} title={r.integrity_passed ? "Integrity checks passed" : "Integrity checks FAILED"}>
              Verified in your browser from the exported bundle. {r.checkpoints_verified}/{r.checkpoints_total} checkpoints, {r.commitments_verified} inclusion proofs, {r.manifest_ballots} manifest ballots.
            </Alert>
            {r.signature_check === "unsupported" && <Alert tone="warn">This browser cannot verify Ed25519 signatures, so checkpoint signatures were not checked here. Use the standalone Python auditor for that.</Alert>}
            {r.errors.length > 0 && <Card title="Errors"><ul className="list-disc space-y-1 pl-5 text-sm text-rose-300">{r.errors.map((e) => <li key={e}>{e}</li>)}</ul></Card>}
            <Table head={["Batch", "Leaves", "Signature", "Root", "Proofs"]}>
              {r.batches.map((b) => <tr key={b.batch_id}><Td>{short(b.batch_id, 6)}</Td><Td>{b.leaves}</Td><Td>{b.signature === null ? <Badge tone="warn">unchecked</Badge> : <Badge tone={b.signature ? "good" : "bad"}>{b.signature ? "valid" : "invalid"}</Badge>}</Td><Td><Badge tone={b.root_ok ? "good" : "bad"}>{b.root_ok ? "matches" : "mismatch"}</Badge></Td><Td>{b.proofs_ok}/{b.leaves}</Td></tr>)}
            </Table>
            <Alert tone="info">Scope: ballot inclusion, ordering and checkpoint authenticity. This is not an end-to-end verifiable tally.</Alert>
          </>
        )}
      </State>
    </div>
  );
}
export default function Page() {
  return (<><PageHeader title="Integrity dashboard" /><RequireRole roles={["auditor", "admin"]}>{() => <Body />}</RequireRole></>);
}
