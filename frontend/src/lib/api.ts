const API_BASE = process.env.NEXT_PUBLIC_API_BASE || "http://localhost:8000";

export async function apiAuthPost(path: string, body: unknown, token: string) {
  const res = await fetch(`${API_BASE}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
    body: JSON.stringify(body),
  });
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

// Strictly identity-independent ballot submission: NEVER sends Authorization or voter headers
export async function submitAnonymousBallot(payload: {
  election_id: string;
  token_serial: string;
  unblinded_signature_hex: string;
  candidate_id: string;
}) {
  const res = await fetch(`${API_BASE}/api/v1/ballots/submit`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}
