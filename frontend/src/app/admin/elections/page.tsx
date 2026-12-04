"use client";
import { useState } from "react";
import { RequireRole } from "@/lib/auth";
import { api } from "@/lib/api";
import { useAsync } from "@/lib/useAsync";
import { Card } from "@/components/ui/card";
import { Input, Textarea } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { Alert } from "@/components/ui/alert";
import { Table, Td } from "@/components/ui/table";
import { PageHeader, State, StatusBadge } from "@/components/Bits";

function Body({ token }: { token: string }) {
  const q = useAsync(() => api.elections(), []);
  const [f, setF] = useState({ title: "", description: "", batch_size: 5 });
  const [err, setErr] = useState<string | null>(null); const [busy, setBusy] = useState(false);
  async function create(e: React.FormEvent) {
    e.preventDefault(); setBusy(true); setErr(null);
    try { await api.createElection(token, f); setF({ title: "", description: "", batch_size: 5 }); await q.reload(); } catch (x) { setErr((x as Error).message); } finally { setBusy(false); }
  }
  return (
    <div className="space-y-6">
      <Card title="Create election" description="Generates a fresh blind-signing key and tally key pair for this election.">
        <form onSubmit={create} className="grid gap-4 md:grid-cols-2">
          <Input label="Title" name="title" required value={f.title} onChange={(e) => setF({ ...f, title: e.target.value })} />
          <Input label="Batch size (ballots per Merkle batch)" name="batch" type="number" min={1} max={500} value={f.batch_size} onChange={(e) => setF({ ...f, batch_size: Number(e.target.value) })} />
          <div className="md:col-span-2"><Textarea label="Description" name="description" value={f.description} onChange={(e) => setF({ ...f, description: e.target.value })} /></div>
          {err && <div className="md:col-span-2"><Alert tone="error">{err}</Alert></div>}
          <div><Button type="submit" disabled={busy || !f.title.trim()}>Create election</Button></div>
        </form>
      </Card>
      <State loading={q.loading} error={q.error}>
        <Table head={["Title", "Status", "Batch size", "Created"]}>
          {q.data?.elections.map((e) => <tr key={e.id}><Td>{e.title}</Td><Td><StatusBadge status={e.status} /></Td><Td>{e.batch_size}</Td><Td>{new Date(e.created_at).toLocaleString()}</Td></tr>)}
        </Table>
      </State>
    </div>
  );
}
export default function Page() {
  return (<><PageHeader title="Elections" /><RequireRole roles={["admin"]}>{(s) => <Body token={s.token} />}</RequireRole></>);
}
