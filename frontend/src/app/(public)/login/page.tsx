import { Card } from "@/components/ui/card";

export default function Page() {
  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-bold text-white">Sign In</h1>
      <Card>
        <p className="text-sm text-slate-300">Authenticate via Argon2id/scrypt credentials to receive a role-scoped HS256 JWT session.</p>
      </Card>
    </div>
  );
}
