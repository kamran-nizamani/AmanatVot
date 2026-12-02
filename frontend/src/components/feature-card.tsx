import type { ReactNode } from "react";

const icons: Record<string, ReactNode> = {
  face: <><circle cx="12" cy="12" r="8.5" /><path d="M8.8 10h.01M15.2 10h.01M8.8 15c1.8 1.8 4.6 1.8 6.4 0M12 3.5v2M3.5 12h2M18.5 12h2" /></>,
  key: <><circle cx="8" cy="15" r="4.5" /><path d="m11.5 11.5 8-8M16 7l3 3M18 5l3 3" /></>,
  audit: <><path d="M7 3.5h7l4 4V20H7z" /><path d="M14 3.5V8h4M10 12h5M10 15.5h5" /><path d="m4 8-1.5 1.5L4 11" /></>,
  shield: <><path d="M12 2.5 20 6v5.8c0 5.3-3.3 8.6-8 11.2-4.7-2.6-8-5.9-8-11.2V6z" /><path d="m8.3 12.3 2.4 2.4 5-5.2" /></>,
};

export function FeatureCard({ icon, eyebrow, title, text, number }: { icon: string; eyebrow: string; title: string; text: string; number: string }) {
  return (
    <article className="feature-card">
      <div className="feature-topline"><span>{eyebrow}</span><span>{number}</span></div>
      <div className="feature-icon"><svg viewBox="0 0 24 24" aria-hidden="true">{icons[icon]}</svg></div>
      <h3>{title}</h3>
      <p>{text}</p>
      <span className="feature-arrow" aria-hidden="true">↗</span>
    </article>
  );
}
