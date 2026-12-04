"use client";
import { useState } from "react";
import { RequireRole } from "@/lib/auth";
import { useBundle } from "@/lib/useBundle";
import { ElectionPicker } from "@/components/ElectionPicker";
import { Card } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Alert } from "@/components/ui/alert";
import { PageHeader, State } from "@/components/Bits";

function download(name: string, data: unknown) {
  const url = URL.createObjectURL(new Blob([JSON.stringify(data, null, 2)], { type: "application/json" }));
  const a = document.createElement("a"); a.href = url; a.download = name; a.click(); URL.revokeObjectURL(url);
}
function Body() {
  const [eid, setEid] = useState("");
  const q = useBundle(eid);
  return (
    <div className="space-y-4">
      <ElectionPicker value={eid} onChange={setEid} />
      <State loading={q.loading} error={q.error}>
        {q.data && (
          <Card title="Machine-readable integrity export">
            <div className="flex flex-wrap gap-2">
              <Button onClick={() => download(`election-${eid.slice(0, 8)}-bundle.json`, q.data!.bundle)}>Download bundle</Button>
              <Button variant="secondary" onClick={() => download(`election-${eid.slice(0, 8)}-integrity-report.json`, q.data!.report)}>Download report</Button>
            </div>
            <Alert tone="info" className="mt-4">Verify offline with <code>python auditor/verify_election.py --bundle &lt;file&gt;</code>, which also checks Ed25519 signatures independently of this website.</Alert>
          </Card>
        )}
      </State>
    </div>
  );
}
export default function Page() {
  return (<><PageHeader title="Audit export" /><RequireRole roles={["auditor", "admin"]}>{() => <Body />}</RequireRole></>);
}
