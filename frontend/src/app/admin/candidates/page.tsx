"use client";
import { useState } from "react";
import { RequireRole } from "@/lib/auth";
import { api } from "@/lib/api";
import { useAsync } from "@/lib/useAsync";
import { ElectionPicker } from "@/components/ElectionPicker";
import { Card } from "@/components/ui/card";
import { Input, Textarea } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { Alert } from "@/components/ui/alert";
import { Table, Td } from "@/components/ui/table";
import { PageHeader, State } from "@/components/Bits";

function Body({ token }: { token: string }) {
  const [eid, setEid] = useState("");
  const q = useAsync(async () => (eid ? (await api.candidates(eid)).candidates : []), [eid]);
  const [f, setF] = useState({ name: "", manifesto: "" });
  const [err, setErr] = useState<string | null>(null);
  async function add(e: React.FormEvent) {
    e.preventDefault(); setErr(null);
    try { await api.addCandidate(token, eid, { ...f, ballot_order: (q.data?.length ?? 0) + 1 }); setF({ name: "", manifesto: "" }); await q.reload(); } catch (x) { setErr((x as Error).message); }
  }
  return (
    <div className="space-y-6">
      <ElectionPicker value={eid} onChange={setEid} />
      <Card title="Add candidate">
        <form onSubmit={add} className="grid gap-4 md:grid-cols-2">
          <Input label="Name" name="name" required value={f.name} onChange={(e) => setF({ ...f, name: e.target.value })} />
          <Textarea label="Manifesto (optional)" name="manifesto" value={f.manifesto} onChange={(e) => setF({ ...f, manifesto: e.target.value })} />
          {err && <div className="md:col-span-2"><Alert tone="error">{err}</Alert></div>}
          <div><Button type="submit" disabled={!eid || !f.name.trim()}>Add candidate</Button></div>
        </form>
      </Card>
      <State loading={q.loading} error={q.error}>
        <Table head={["#", "Candidate", "Manifesto"]}>{q.data?.map((c) => <tr key={c.id}><Td>{c.ballot_order}</Td><Td>{c.name}</Td><Td>{c.manifesto}</Td></tr>)}</Table>
      </State>
    </div>
  );
}
export default function Page() {
  return (<><PageHeader title="Candidates" /><RequireRole roles={["admin"]}>{(s) => <Body token={s.token} />}</RequireRole></>);
}
