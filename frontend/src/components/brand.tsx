import Link from "next/link";

export function Brand({ compact = false }: { compact?: boolean }) {
  return (
    <Link className="brand" href="/" aria-label="AmanatVote home">
      <span className="brand-mark" aria-hidden="true">
        <svg viewBox="0 0 40 44" role="img">
          <path d="M20 2 36 8v12c0 10-6.8 17.5-16 22C10.8 37.5 4 30 4 20V8L20 2Z" />
          <path d="m12.2 21.8 5.2 5.1 10.7-11.4" />
        </svg>
      </span>
      <span className="brand-name">Amanat<span>Vote</span></span>
      {!compact && <span className="brand-beta">RESEARCH PROTOTYPE</span>}
    </Link>
  );
}
