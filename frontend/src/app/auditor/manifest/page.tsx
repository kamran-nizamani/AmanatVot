"use client";
import { useState } from "react";
import { RequireRole } from "@/lib/auth";
import { useBundle } from "@/lib/useBundle";
import { ElectionPicker } from "@/components/ElectionPicker";
import { Table, Td } from "@/components/ui/table";
import { PageHeader, State, short } from "@/components/Bits";

function Body() {
  const [eid, setEid] = useState("");
  const q = useBundle(eid);
  const m = q.data?.bundle.anonymous_ballot_manifest ?? [];
  return (
    <div className="space-y-4">
      <ElectionPicker value={eid} onChange={setEid} />
      <State loading={q.loading} error={q.error}>
        <p className="text-sm text-slate-400">{m.length} accepted ballots. Each row is a nullifier and commitment; no voter or choice data exists in this manifest.</p>
        <Table head={["Nullifier", "Commitment", "Batch", "Time bucket"]}>
          {m.map((b) => <tr key={b.id}><Td><code className="text-xs">{short(b.nullifier_hash, 8)}</code></Td><Td><code className="text-xs">{short(b.commitment_hash, 8)}</code></Td><Td>{b.batch_id ? short(b.batch_id, 6) : "pending"}</Td><Td>{b.submitted_at_bucket}</Td></tr>)}
        </Table>
      </State>
    </div>
  );
}
export default function Page() {
  return (<><PageHeader title="Election manifest" /><RequireRole roles={["auditor", "admin"]}>{() => <Body />}</RequireRole></>);
}
