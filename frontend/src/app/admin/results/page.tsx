"use client";
import { useState } from "react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { RequireRole } from "@/lib/auth";
import { api } from "@/lib/api";
import { useAsync } from "@/lib/useAsync";
import { ElectionPicker } from "@/components/ElectionPicker";
import { Card } from "@/components/ui/card";
import { Alert } from "@/components/ui/alert";
import { PageHeader, State } from "@/components/Bits";

function Body() {
  const [eid, setEid] = useState("");
  const q = useAsync(async () => (eid ? { r: (await api.results(eid)).results, e: (await api.elections()).elections.find((x) => x.id === eid) } : null), [eid]);
  const tallied = q.data?.e?.status === "tallied";
  return (
    <div className="space-y-4">
      <ElectionPicker value={eid} onChange={setEid} />
      <State loading={q.loading} error={q.error}>
        {q.data && !tallied && <Alert tone="info">Results appear only after the election is closed and tallied.</Alert>}
        {q.data && tallied && (
          <Card title="Aggregate result">
            <div className="h-72"><ResponsiveContainer width="100%" height="100%"><BarChart data={q.data.r}><CartesianGrid stroke="#1e293b" /><XAxis dataKey="candidate_name" stroke="#94a3b8" /><YAxis allowDecimals={false} stroke="#94a3b8" /><Tooltip contentStyle={{ background: "#0f172a", border: "1px solid #334155" }} /><Bar dataKey="votes" fill="#10b981" /></BarChart></ResponsiveContainer></div>
            <Alert tone="warn" className="mt-4">Counts come from the tally service decrypting every ballot with the election tally key. They are not independently verifiable by a protocol; auditors can verify only ballot inclusion.</Alert>
          </Card>
        )}
      </State>
    </div>
  );
}
export default function Page() {
  return (<><PageHeader title="Aggregate results" /><RequireRole roles={["admin"]}>{() => <Body />}</RequireRole></>);
}
