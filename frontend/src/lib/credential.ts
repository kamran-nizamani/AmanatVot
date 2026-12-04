// Blind-credential helpers. Everything secret (serial, blinding factor) stays in the browser.
import { blindMessage, generateTokenSerial, hashCredentialMessage, unblindSignature } from "./blindRsa";
import { api } from "./api";

export interface StoredCredential { election_id: string; token_serial: string; unblinded_signature_hex: string }
const key = (id: string) => `amanatvote.credential.${id}`;

export function loadCredential(electionId: string): StoredCredential | null {
  try { const v = localStorage.getItem(key(electionId)); return v ? JSON.parse(v) : null; } catch { return null; }
}
export function saveCredential(c: StoredCredential) {
  try { localStorage.setItem(key(c.election_id), JSON.stringify(c)); } catch { /* storage unavailable */ }
}
export function clearCredential(electionId: string) {
  try { localStorage.removeItem(key(electionId)); } catch { /* ignore */ }
}

export async function obtainCredential(token: string, electionId: string): Promise<StoredCredential> {
  const pk = await api.publicKey(electionId);
  const n = BigInt("0x" + pk.n_hex), e = BigInt(pk.e);
  const serial = generateTokenSerial();
  const m = await hashCredentialMessage(electionId, serial, n);
  const { blindedHex, r } = blindMessage(m, e, n);
  const { blind_signature_hex } = await api.issueBlind(token, electionId, blindedHex);
  const cred = { election_id: electionId, token_serial: serial, unblinded_signature_hex: unblindSignature(blind_signature_hex, r, n) };
  saveCredential(cred);   // serial never leaves the browser until the anonymous ballot is cast
  return cred;
}

export interface Receipt { election_id: string; commitment: string; submitted_at_bucket: string }
const rkey = (id: string) => `amanatvote.receipt.${id}`;
export const saveReceipt = (r: Receipt) => { try { localStorage.setItem(rkey(r.election_id), JSON.stringify(r)); } catch { /* ignore */ } };
export const loadReceipt = (id: string): Receipt | null => { try { const v = localStorage.getItem(rkey(id)); return v ? JSON.parse(v) : null; } catch { return null; } };
