// Browser-side Merkle verification mirroring backend/shared/merkle.py (domain-separated SHA-256).
const enc = new TextEncoder();

async function sha256Hex(prefix: number, ...parts: string[]): Promise<string> {
  const body = enc.encode(parts.join(""));
  const buf = new Uint8Array(body.length + 1);
  buf[0] = prefix;
  buf.set(body, 1);
  const d = new Uint8Array(await crypto.subtle.digest("SHA-256", buf));
  return Array.from(d, (b) => b.toString(16).padStart(2, "0")).join("");
}
export const hashLeaf = (commitmentHex: string) => sha256Hex(0x00, commitmentHex);
export const hashNode = (l: string, r: string) => sha256Hex(0x01, l, r);

export async function merkleRoot(commitments: string[]): Promise<string> {
  if (!commitments.length) throw new Error("empty batch");
  let level = await Promise.all(commitments.map(hashLeaf));
  while (level.length > 1) {
    const next: string[] = [];
    for (let i = 0; i < level.length; i += 2) next.push(await hashNode(level[i], level[i + 1] ?? level[i]));
    level = next;
  }
  return level[0];
}

export async function verifyProof(commitment: string, proof: { position: string; hash: string }[], root: string): Promise<boolean> {
  let cur = await hashLeaf(commitment);
  for (const step of proof) {
    if (step.position === "right") cur = await hashNode(cur, step.hash);
    else if (step.position === "left") cur = await hashNode(step.hash, cur);
    else return false;
  }
  return cur === root;
}

/** Ed25519 via Web Crypto. Returns null when the browser does not support Ed25519. */
export async function verifyEd25519(message: string, sigB64: string, pubPem: string): Promise<boolean | null> {
  try {
    const der = Uint8Array.from(atob(pubPem.replace(/-----[^-]+-----|\s/g, "")), (c) => c.charCodeAt(0));
    const key = await crypto.subtle.importKey("spki", der, { name: "Ed25519" }, false, ["verify"]);
    const sig = Uint8Array.from(atob(sigB64), (c) => c.charCodeAt(0));
    return await crypto.subtle.verify({ name: "Ed25519" }, key, sig, enc.encode(message));
  } catch (e) {
    if (e instanceof DOMException && (e.name === "NotSupportedError" || e.name === "SyntaxError")) return null;
    return false;
  }
}
