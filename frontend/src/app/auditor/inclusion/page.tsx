"use client";
import { useState } from "react";
import { api, ApiError, type ProofResponse } from "@/lib/api";
import { verifyEd25519, verifyProof } from "@/lib/merkle";
import { RequireRole } from "@/lib/auth";
import { Card } from "@/components/ui/card";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { PageHeader, short } from "@/components/Bits";

function Body() {
  const [hash, setHash] = useState("");
  const [res, setRes] = useState<{ path: boolean; sig: boolean | null; p: ProofResponse } | null>(null);
  const [msg, setMsg] = useState<string | null>(null);
  async function check() {
    setMsg(null); setRes(null);
    try {
      const p = await api.proof(hash.trim());
      const path = await verifyProof(p.commitment_hash, p.proof, p.merkle_root);
      const cps = (await api.checkpoints(p.election_id)).checkpoints.find((c) => c.batch_id === p.batch_id);
      const sig = cps ? await verifyEd25519(`${p.election_id}|${p.batch_id}|${p.merkle_root}|${cps.leaf_count}`, p.signature_b64, p.auditor_public_key_pem) : false;
      setRes({ path, sig, p });
    } catch (e) { setMsg(e instanceof ApiError && e.status === 404 ? "Commitment not found in any sealed batch." : (e as Error).message); }
  }
  return (
    <div className="max-w-2xl space-y-4">
      <Card title="Ballot inclusion check">
        <div className="space-y-3"><Input label="Ballot commitment (receipt)" value={hash} onChange={(e) => setHash(e.target.value)} /><Button onClick={check} disabled={hash.trim().length < 16}>Verify</Button></div>
      </Card>
      {msg && <Alert tone="warn">{msg}</Alert>}
      {res && (
        <Alert tone={res.path && res.sig !== false ? "success" : "error"} title={res.path ? "Merkle path valid" : "Merkle path INVALID"}>
          Root {short(res.p.merkle_root, 12)}, leaf {res.p.leaf_index + 1}. Checkpoint signature: {res.sig === null ? "not checkable in this browser" : res.sig ? "valid" : "invalid"}.
        </Alert>
      )}
    </div>
  );
}
export default function Page() {
  return (<><PageHeader title="Ballot inclusion verification" /><RequireRole roles={["auditor", "admin"]}>{() => <Body />}</RequireRole></>);
}
