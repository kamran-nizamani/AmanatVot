import { Card } from "@/components/ui/card";

export default function Page() {
  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-bold text-white">Anonymous Credential Generation</h1>
      <Card>
        <p className="text-sm text-slate-300">Generates a CSPRNG token serial in-browser, blinds it via BigInt modular exponentiation, obtains a blind RSA signature, and unblinds locally.</p>
      </Card>
    </div>
  );
}
