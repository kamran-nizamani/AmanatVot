"use client";
import { useState } from "react";
import { useRouter } from "next/navigation";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { Alert } from "@/components/ui/alert";

export default function RegisterPage() {
  const { login } = useAuth();
  const router = useRouter();
  const [f, setF] = useState({ full_name: "", student_or_voter_code: "", email: "", password: "" });
  const [err, setErr] = useState<string | null>(null); const [busy, setBusy] = useState(false);
  const set = (k: keyof typeof f) => (e: React.ChangeEvent<HTMLInputElement>) => setF({ ...f, [k]: e.target.value });
  async function submit(e: React.FormEvent) {
    e.preventDefault(); setBusy(true); setErr(null);
    try { await api.register(f); await login(f.email, f.password); router.push("/voter/dashboard"); }
    catch (x) { setErr(x instanceof Error ? x.message : "Registration failed"); } finally { setBusy(false); }
  }
  return (
    <div className="mx-auto max-w-md space-y-4">
      <h1 className="text-2xl font-bold text-white">Voter registration</h1>
      <Alert tone="info">Use synthetic details only. This is a research prototype and is not connected to any real student or voter registry.</Alert>
      <Card>
        <form onSubmit={submit} className="space-y-4">
          <Input label="Full name" name="full_name" required value={f.full_name} onChange={set("full_name")} />
          <Input label="Student / voter code" name="student_or_voter_code" required value={f.student_or_voter_code} onChange={set("student_or_voter_code")} />
          <Input label="Email" name="email" type="email" autoComplete="username" required value={f.email} onChange={set("email")} />
          <Input label="Password (12+ characters)" name="password" type="password" autoComplete="new-password" minLength={12} required value={f.password} onChange={set("password")} />
          {err && <Alert tone="error">{err}</Alert>}
          <Button type="submit" disabled={busy} className="w-full">{busy ? "Creating…" : "Create account"}</Button>
        </form>
      </Card>
    </div>
  );
}
