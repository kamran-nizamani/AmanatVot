import Link from "next/link";
import { Brand } from "@/components/brand";
import { FeatureCard } from "@/components/feature-card";

const features = [
  {
    icon: "face",
    eyebrow: "01 / ELIGIBILITY",
    number: "AI",
    title: "Biometric trust gateway",
    text: "Face matching and presentation-attack checks help confirm eligibility, with a review path when automated verification is uncertain.",
  },
  {
    icon: "key",
    eyebrow: "02 / PRIVACY",
    number: "BLIND",
    title: "Anonymous voting pass",
    text: "A blind-signed, election-specific credential is designed to separate voter eligibility from the ballot submission process.",
  },
  {
    icon: "shield",
    eyebrow: "03 / PROTECTION",
    number: "DATA",
    title: "Metadata-aware ballot box",
    text: "Independent services, one-time nullifiers and reduced timestamp exposure help limit identity-to-ballot correlation.",
  },
  {
    icon: "audit",
    eyebrow: "04 / ASSURANCE",
    number: "PROOF",
    title: "Verifiable election record",
    text: "Merkle commitments and inclusion proofs let an auditor check recorded ballot integrity without exposing voter identity.",
  },
];

const stages = [
  ["01", "Confirm eligibility", "A registered voter completes an identity and biometric check."],
  ["02", "Issue an anonymous pass", "The credential issuer signs a blinded token without learning its final serial."],
  ["03", "Submit a private ballot", "The ballot service checks the credential and one-time nullifier, separately from identity."],
  ["04", "Audit the record", "An independent verifier checks published commitments and inclusion proofs."],
];

export default function Home() {
  return (
    <main>
      <div className="ambient ambient-one" />
      <div className="ambient ambient-two" />
      <header className="site-header wrap">
        <Brand />
        <nav className="main-nav" aria-label="Main navigation">
          <a href="#how-it-works">How it works</a>
          <a href="#security">Security model</a>
          <a href="#research">Research</a>
        </nav>
        <div className="header-actions">
          <Link className="text-link" href="#research">Explore research</Link>
          <Link className="text-link" href="/login">Sign in</Link>
          <Link className="button button-small button-outline" href="/register">Register <span>↗</span></Link>
        </div>
      </header>

      <section className="hero wrap">
        <div className="hero-copy">
          <div className="eyebrow"><span className="status-dot" /> PRIVACY-FIRST E-VOTING RESEARCH</div>
          <h1>Trust the identity.<br /><span>Protect the vote.</span></h1>
          <p className="hero-lead">AmanatVote explores a different approach to digital elections: verify voter eligibility with biometrics, separate identity from the ballot, and make the recorded election independently auditable.</p>
          <div className="hero-actions">
            <Link className="button button-primary" href="#how-it-works">Explore the system <span>→</span></Link>
            <Link className="button button-quiet" href="#security">View security model <span>↗</span></Link>
          </div>
          <div className="hero-note"><span className="note-icon">⌁</span><span>Designed as a research prototype. Not certified for public elections.</span></div>
        </div>
        <div className="hero-visual" aria-label="Concept illustration of identity protection and an anonymous ballot">
          <div className="visual-orbit orbit-a" />
          <div className="visual-orbit orbit-b" />
          <div className="visual-grid" />
          <div className="visual-glow" />
          <div className="visual-shield">
            <svg viewBox="0 0 180 204" aria-hidden="true">
              <defs><linearGradient id="shieldFill" x1="0" x2="1" y1="0" y2="1"><stop offset="0" stopColor="#164b85" /><stop offset="1" stopColor="#071a37" /></linearGradient><linearGradient id="shieldStroke" x1="0" x2="1"><stop offset="0" stopColor="#73d7ff" /><stop offset="1" stopColor="#2778ff" /></linearGradient></defs>
              <path d="M90 7 162 33v55c0 49-29 83-72 108C47 171 18 137 18 88V33L90 7Z" fill="url(#shieldFill)" stroke="url(#shieldStroke)" strokeWidth="4" />
              <path d="m52 99 24 24 54-57" fill="none" stroke="#4ae5c1" strokeWidth="11" strokeLinecap="round" strokeLinejoin="round" />
            </svg>
          </div>
          <div className="orbit-chip chip-identity"><span className="chip-icon">◎</span><span><b>Identity</b><small>Verified separately</small></span></div>
          <div className="orbit-chip chip-ballot"><span className="chip-icon">▤</span><span><b>Ballot</b><small>Unlinked by design</small></span></div>
          <div className="visual-caption"><span className="caption-line" /> IDENTITY LAYER <span className="caption-separator">/</span> BALLOT LAYER</div>
        </div>
      </section>

      <section className="principles wrap" id="security">
        <div className="section-heading compact-heading">
          <div><div className="eyebrow">THE AMANAT PRINCIPLE</div><h2>One election. <span>Separate trust boundaries.</span></h2></div>
          <p>Biometric eligibility, anonymous ballot submission and independent audit are treated as distinct responsibilities—not one all-powerful application.</p>
        </div>
        <div className="feature-grid">
          {features.map((feature) => <FeatureCard key={feature.number} {...feature} />)}
        </div>
      </section>

      <section className="workflow-section" id="how-it-works">
        <div className="wrap workflow-wrap">
          <div className="section-heading">
            <div><div className="eyebrow">SYSTEM WORKFLOW</div><h2>From verified eligibility<br /><span>to an auditable record.</span></h2></div>
            <p>The workflow is intentionally split so the service that verifies a person does not receive their final ballot credential or learn their candidate selection.</p>
          </div>
          <div className="workflow-grid">
            {stages.map(([num, title, text], index) => (
              <article className="workflow-step" key={num}>
                <div className="step-top"><span>{num}</span>{index < stages.length - 1 && <i />}</div>
                <h3>{title}</h3><p>{text}</p>
              </article>
            ))}
          </div>
        </div>
      </section>

      <section className="research-section wrap" id="research">
        <div className="research-panel">
          <div className="research-copy">
            <div className="eyebrow">RESEARCH DIRECTION</div>
            <h2>Privacy that can be <span>tested, not just promised.</span></h2>
            <p>AmanatVote will compare a conventional face-login voting baseline with blind credentials and privacy-aware batching. The goal is to measure biometric reliability, metadata leakage, duplicate-vote resistance and audit integrity.</p>
            <div className="research-tags"><span>FAR / FRR</span><span>APCER / BPCER</span><span>Linkability tests</span><span>Merkle proofs</span></div>
          </div>
          <div className="research-art" aria-hidden="true">
            <div className="ring ring-one" /><div className="ring ring-two" /><div className="ring ring-three" />
            <div className="research-core"><span>AV</span><small>VERIFY / SEPARATE / AUDIT</small></div>
            <div className="research-node node-a">BIOMETRICS</div><div className="research-node node-b">CREDENTIAL</div><div className="research-node node-c">INTEGRITY</div>
          </div>
        </div>
      </section>

      <section className="closing wrap" id="contact">
        <div><div className="eyebrow">BUILT FOR RESEARCH</div><h2>Make trust measurable.</h2><p>Explore the architecture, test the threat model and inspect the evidence behind every claim.</p></div>
        <Link className="button button-primary" href="#security">Explore the principles <span>→</span></Link>
      </section>

      <footer className="site-footer wrap">
        <Brand compact />
        <p>© {new Date().getFullYear()} AmanatVote Research Prototype</p>
        <span>Trust in identity. Privacy in every vote.</span>
      </footer>
    </main>
  );
}
