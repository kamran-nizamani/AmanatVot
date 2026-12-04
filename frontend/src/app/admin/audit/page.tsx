"use client";
import { useState } from "react";
import { RequireRole } from "@/lib/auth";
import { api } from "@/lib/api";
import { useAsync } from "@/lib/useAsync";
import { ElectionPicker } from "@/components/ElectionPicker";
import { Table, Td } from "@/components/ui/table";
import { PageHeader, State, short } from "@/components/Bits";

function Body() {
  const [eid, setEid] = useState("");
  const q = useAsync(async () => (eid ? { cps: (await api.checkpoints(eid)).checkpoints, batches: (await api.batches(eid)).batches } : null), [eid]);
  return (
    <div className="space-y-4">
      <ElectionPicker value={eid} onChange={setEid} />
      <State loading={q.loading} error={q.error}>
        <h2 className="text-lg font-semibold text-white">Ballot batches</h2>
        <Table head={["Seq", "Status", "Ballots", "Window start", "Sealed"]}>{q.data?.batches.map((b) => <tr key={b.id}><Td>{b.batch_sequence}</Td><Td>{b.status}</Td><Td>{b.ballot_count}</Td><Td>{b.window_start_bucket}</Td><Td>{b.flushed_at_bucket ?? "—"}</Td></tr>)}</Table>
        <h2 className="pt-2 text-lg font-semibold text-white">Signed checkpoints</h2>
        <Table head={["Batch", "Merkle root", "Leaves", "Created"]}>{q.data?.cps.map((c) => <tr key={c.id}><Td>{short(c.batch_id, 6)}</Td><Td><code className="text-xs">{short(c.merkle_root, 12)}</code></Td><Td>{c.leaf_count}</Td><Td>{new Date(c.created_at).toLocaleString()}</Td></tr>)}</Table>
      </State>
    </div>
  );
}
export default function Page() {
  return (<><PageHeader title="Administrative audit" subtitle="Batch and checkpoint history. Contains no voter identifiers or candidate choices." /><RequireRole roles={["admin"]}>{() => <Body />}</RequireRole></>);
}
