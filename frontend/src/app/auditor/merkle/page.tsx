"use client";
import { useState } from "react";
import { RequireRole } from "@/lib/auth";
import { useBundle } from "@/lib/useBundle";
import { ElectionPicker } from "@/components/ElectionPicker";
import { Badge } from "@/components/ui/badge";
import { Table, Td } from "@/components/ui/table";
import { PageHeader, State } from "@/components/Bits";

function Body() {
  const [eid, setEid] = useState("");
  const q = useBundle(eid);
  const cps = q.data?.bundle.checkpoints ?? [];
  const rep = q.data?.report.batches ?? [];
  return (
    <div className="space-y-4">
      <ElectionPicker value={eid} onChange={setEid} />
      <State loading={q.loading} error={q.error}>
        <Table head={["Signed Merkle root", "Leaves", "Root recomputed", "Signature"]}>
          {cps.map((c, i) => (
            <tr key={c.id}>
              <Td><code className="break-all text-xs">{c.merkle_root}</code></Td><Td>{c.leaf_count}</Td>
              <Td><Badge tone={rep[i]?.root_ok ? "good" : "bad"}>{rep[i]?.root_ok ? "matches" : "mismatch"}</Badge></Td>
              <Td>{rep[i]?.signature === null ? <Badge tone="warn">unchecked</Badge> : <Badge tone={rep[i]?.signature ? "good" : "bad"}>{rep[i]?.signature ? "valid" : "invalid"}</Badge>}</Td>
            </tr>
          ))}
        </Table>
      </State>
    </div>
  );
}
export default function Page() {
  return (<><PageHeader title="Merkle root verification" subtitle="Each root is recomputed in your browser from the ordered commitments and compared with the signed value." /><RequireRole roles={["auditor", "admin"]}>{() => <Body />}</RequireRole></>);
}
