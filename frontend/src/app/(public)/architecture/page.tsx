import { Card } from "@/components/ui/card";

export default function Page() {
  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-bold text-white">Security Architecture</h1>
      <Card>
        <p className="text-sm text-slate-300">Five isolated FastAPI microservices backed by five least-privilege Neon PostgreSQL schemas (identity, credential, ballot, tally, audit).</p>
      </Card>
    </div>
  );
}
