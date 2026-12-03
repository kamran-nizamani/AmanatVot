import Link from "next/link";
export function Navbar() {
  const links = [
    ["Home", "/"],
    ["Architecture", "/architecture"],
    ["Voter Portal", "/voter/dashboard"],
    ["Admin", "/admin/dashboard"],
    ["Auditor", "/auditor/dashboard"],
    ["Research Lab", "/research/reports"],
  ];
  return (
    <header className="border-b border-slate-800 bg-slate-950/90 backdrop-blur">
      <div className="mx-auto flex max-w-6xl items-center justify-between px-6 py-4">
        <Link href="/" className="text-lg font-bold tracking-tight text-emerald-400">AmanatVote</Link>
        <nav className="flex flex-wrap gap-4 text-sm text-slate-300">
          {links.map(([label, href]) => (
            <Link key={href} href={href} className="hover:text-emerald-400">{label}</Link>
          ))}
        </nav>
      </div>
    </header>
  );
}
