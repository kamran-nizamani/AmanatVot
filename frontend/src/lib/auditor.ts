// Port of auditor/verify_election.py so the auditor pages verify in the browser, not on trust.
import type { Bundle } from "./api";
import { merkleRoot, verifyEd25519, verifyProof } from "./merkle";
import { hashLeaf, hashNode } from "./merkle";

export interface BatchReport { batch_id: string; leaves: number; signature: boolean | null; root_ok: boolean; proofs_ok: number; error?: string }
export interface AuditReport {
  election_id: string; integrity_passed: boolean; checkpoints_total: number; checkpoints_verified: number;
  commitments_verified: number; manifest_ballots: number; errors: string[]; signature_check: "verified" | "unsupported"; batches: BatchReport[];
}

async function proofFor(hashes: string[], index: number) {
  let level = await Promise.all(hashes.map(hashLeaf));
  const proof: { position: "left" | "right"; hash: string }[] = [];
  let idx = index;
  while (level.length > 1) {
    if (idx % 2 === 0) proof.push({ position: "right", hash: level[idx + 1] ?? level[idx] });
    else proof.push({ position: "left", hash: level[idx - 1] });
    const next: string[] = [];
    for (let i = 0; i < level.length; i += 2) next.push(await hashNode(level[i], level[i + 1] ?? level[i]));
    level = next; idx = Math.floor(idx / 2);
  }
  return proof;
}

export async function verifyBundle(b: Bundle): Promise<AuditReport> {
  const errors: string[] = [];
  const byBatch = new Map<string, Bundle["commitments"]>();
  for (const c of b.commitments) byBatch.set(c.batch_id, [...(byBatch.get(c.batch_id) ?? []), c]);
  const batches: BatchReport[] = [];
  let verified = 0, proofs = 0, sigUnsupported = false;

  for (const cp of b.checkpoints) {
    const rep: BatchReport = { batch_id: cp.batch_id, leaves: cp.leaf_count, signature: null, root_ok: false, proofs_ok: 0 };
    batches.push(rep);
    const sig = await verifyEd25519(`${b.election_id}|${cp.batch_id}|${cp.merkle_root}|${cp.leaf_count}`, cp.signature_b64, cp.auditor_public_key_pem);
    rep.signature = sig;
    if (sig === null) sigUnsupported = true;
    if (sig === false) { rep.error = "checkpoint signature INVALID"; errors.push(`Batch ${cp.batch_id}: ${rep.error}`); continue; }
    const rows = [...(byBatch.get(cp.batch_id) ?? [])].sort((x, y) => x.leaf_index - y.leaf_index);
    if (rows.length !== cp.leaf_count) { rep.error = `expected ${cp.leaf_count} leaves, found ${rows.length} (deletion/insertion)`; errors.push(`Batch ${cp.batch_id}: ${rep.error}`); continue; }
    if (rows.some((r, i) => r.leaf_index !== i)) { rep.error = "non-contiguous leaf indices"; errors.push(`Batch ${cp.batch_id}: ${rep.error}`); continue; }
    const hashes = rows.map((r) => r.commitment_hash);
    if ((await merkleRoot(hashes)) !== cp.merkle_root) { rep.error = "recomputed root differs from signed root (modification/reordering)"; errors.push(`Batch ${cp.batch_id}: ${rep.error}`); continue; }
    rep.root_ok = true;
    for (let i = 0; i < hashes.length; i++) {
      if (await verifyProof(hashes[i], await proofFor(hashes, i), cp.merkle_root)) { rep.proofs_ok++; proofs++; }
      else errors.push(`Batch ${cp.batch_id} leaf ${i}: inclusion proof failed`);
    }
    verified++;
  }
  const committed = new Set(b.commitments.map((c) => c.commitment_hash));
  const nulls = b.anonymous_ballot_manifest.map((m) => m.nullifier_hash);
  if (new Set(nulls).size !== nulls.length) errors.push("Manifest contains duplicate nullifier hashes");
  const missing = b.anonymous_ballot_manifest.filter((m) => !committed.has(m.commitment_hash)).length;
  if (missing) errors.push(`${missing} ballots in manifest missing from committed Merkle log`);
  return {
    election_id: b.election_id, integrity_passed: errors.length === 0, checkpoints_total: b.checkpoints.length,
    checkpoints_verified: verified, commitments_verified: proofs, manifest_ballots: b.anonymous_ballot_manifest.length,
    errors, signature_check: sigUnsupported ? "unsupported" : "verified", batches,
  };
}
