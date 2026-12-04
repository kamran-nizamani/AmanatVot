export const API_BASE = process.env.NEXT_PUBLIC_API_BASE || "http://localhost:8000";

export class ApiError extends Error {
  status: number;
  detail: unknown;
  constructor(status: number, detail: unknown) {
    super(typeof detail === "string" ? detail : (detail as { error?: string })?.error ?? `Request failed (${status})`);
    this.status = status;
    this.detail = detail;
  }
}

async function request<T>(path: string, init: RequestInit & { token?: string | null } = {}): Promise<T> {
  const { token, ...rest } = init;
  const headers: Record<string, string> = { ...(rest.headers as Record<string, string> | undefined) };
  if (rest.body) headers["Content-Type"] = "application/json";
  if (token) headers.Authorization = `Bearer ${token}`;
  let res: Response;
  try {
    res = await fetch(`${API_BASE}${path}`, { ...rest, headers, credentials: "omit", cache: "no-store" });
  } catch {
    throw new ApiError(0, `Cannot reach the AmanatVote API at ${API_BASE}`);
  }
  const text = await res.text();
  let data: unknown = text;
  try { data = text ? JSON.parse(text) : null; } catch { /* keep text */ }
  if (!res.ok) {
    const detail = data && typeof data === "object" && "detail" in (data as object) ? (data as { detail: unknown }).detail : data;
    throw new ApiError(res.status, detail);
  }
  return data as T;
}

export const get = <T,>(path: string, token?: string | null) => request<T>(path, { method: "GET", token });
export const post = <T,>(path: string, body?: unknown, token?: string | null) =>
  request<T>(path, { method: "POST", body: JSON.stringify(body ?? {}), token });

/** Ballot submission is identity-independent: no token, no cookies, no voter headers. */
export const postAnonymous = <T,>(path: string, body: unknown) =>
  request<T>(path, { method: "POST", body: JSON.stringify(body) });

// ---- types mirroring the FastAPI services -------------------------------------------
export type Role = "voter" | "admin" | "auditor" | "researcher";
export interface LoginResponse { access_token: string; role: Role; voter_id: string | null }
export interface Me {
  role: Role; voter_id: string | null; full_name?: string; enrollment_status?: string;
  biometric_verified?: boolean; fallback_requested?: boolean; fallback_approved?: boolean;
  failed_attempts?: number; locked_until?: string | null;
}
export interface Election {
  id: string; title: string; description: string; status: "draft" | "open" | "closed" | "tallied";
  batch_size: number; created_at: string; opened_at: string | null; closed_at: string | null;
}
export interface Candidate { id: string; name: string; manifesto: string; ballot_order: number }
export interface VoterRow {
  id: string; student_or_voter_code: string; full_name: string; enrollment_status: string;
  biometric_verified: boolean; fallback_approved: boolean; fallback_requested: boolean;
}
export interface Checkpoint {
  id: string; election_id: string; batch_id: string; merkle_root: string; leaf_count: number;
  signature_b64: string; auditor_public_key_pem: string; created_at: string;
}
export interface Bundle {
  election_id: string; exported_at: string; verification_scope: string;
  checkpoints: Checkpoint[];
  commitments: { batch_id: string; leaf_index: number; commitment_hash: string }[];
  anonymous_ballot_manifest: { id: string; batch_id: string | null; nullifier_hash: string; commitment_hash: string; submitted_at_bucket: string }[];
}
export interface ProofResponse {
  election_id: string; batch_id: string; leaf_index: number; commitment_hash: string; merkle_root: string;
  signature_b64: string; auditor_public_key_pem: string; proof: { position: "left" | "right"; hash: string }[]; note: string;
}

export const api = {
  login: (email: string, password: string) => post<LoginResponse>("/api/v1/identity/login", { email, password }),
  register: (b: { email: string; password: string; full_name: string; student_or_voter_code: string }) =>
    post<{ user_id: string; voter_id: string | null }>("/api/v1/identity/register", { ...b, role: "voter" }),
  me: (t: string) => get<Me>("/api/v1/identity/me", t),
  enrollFace: (t: string, image_b64: string, second_frame_b64: string) =>
    post<{ status: string; quality_score: number; pad_score: number; embedding_backend: string }>("/api/v1/identity/enroll-face", { image_b64, second_frame_b64 }, t),
  verifyFace: (t: string, image_b64: string, second_frame_b64: string) =>
    post<{ decision: string; similarity_score: number; pad_score: number; quality_score: number }>("/api/v1/identity/verify-face", { image_b64, second_frame_b64 }, t),
  requestFallback: (t: string, reason: string) => post("/api/v1/identity/fallback/request", { reason }, t),
  approveFallback: (t: string, voter_id: string, reason?: string) => post("/api/v1/identity/fallback/approve", { voter_id, ...(reason ? { reason } : {}) }, t),
  voters: (t: string) => get<{ voters: VoterRow[] }>("/api/v1/identity/voters", t),
  stats: (t: string) => get<{ decisions: Record<string, number> }>("/api/v1/identity/stats", t),
  elections: () => get<{ elections: Election[] }>("/api/v1/tally/elections"),
  createElection: (t: string, b: { title: string; description: string; batch_size: number }) => post<{ election_id: string }>("/api/v1/tally/elections", b, t),
  candidates: (id: string) => get<{ candidates: Candidate[] }>(`/api/v1/tally/elections/${id}/candidates`),
  addCandidate: (t: string, id: string, b: { name: string; manifesto: string; ballot_order: number }) => post(`/api/v1/tally/elections/${id}/candidates`, b, t),
  setEligibility: (t: string, id: string, voter_id: string, is_eligible: boolean) => post(`/api/v1/tally/elections/${id}/eligibility`, { voter_id, is_eligible }, t),
  openElection: (t: string, id: string) => post(`/api/v1/tally/elections/${id}/open`, {}, t),
  closeElection: (t: string, id: string) => post(`/api/v1/tally/elections/${id}/close`, {}, t),
  tally: (t: string, id: string) => post<{ total_ballots_decrypted: number }>(`/api/v1/tally/elections/${id}/tally`, {}, t),
  results: (id: string) => get<{ results: { candidate_id: string; candidate_name: string; votes: number }[] }>(`/api/v1/tally/elections/${id}/results`),
  publicKey: (id: string) => get<{ n_hex: string; e: number; status: string }>(`/api/v1/credentials/public-key/${id}`),
  issueBlind: (t: string, election_id: string, blinded_message_hex: string) =>
    post<{ blind_signature_hex: string }>("/api/v1/credentials/issue-blind", { election_id, blinded_message_hex }, t),
  submitBallot: (b: { election_id: string; token_serial: string; unblinded_signature_hex: string; candidate_id: string }) =>
    postAnonymous<{ receipt_commitment: string; batch_flushed: boolean; submitted_at_bucket: string }>("/api/v1/ballots/submit", b),
  batches: (id: string) => get<{ batches: { id: string; batch_sequence: number; ballot_count: number; status: string; window_start_bucket: string; flushed_at_bucket: string | null }[] }>(`/api/v1/ballots/batches/${id}`),
  flushBatch: (id: string) => post<{ status: string }>(`/api/v1/ballots/batches/flush/${id}`, {}),
  checkpoints: (id: string) => get<{ checkpoints: Checkpoint[] }>(`/api/v1/audit/checkpoints/${id}`),
  proof: (commitment: string) => get<ProofResponse>(`/api/v1/audit/proof/${commitment}`),
  exportBundle: (id: string) => get<Bundle>(`/api/v1/audit/export/${id}`),
};
