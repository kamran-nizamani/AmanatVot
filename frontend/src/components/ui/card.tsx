import React from "react";
export function Card({ title, children, className = "" }: { title?: string; children: React.ReactNode; className?: string }) {
  return (
    <div className={`rounded-xl border border-slate-800 bg-slate-900/70 p-5 shadow-sm ${className}`}>
      {title && <h3 className="mb-3 text-lg font-semibold text-slate-100">{title}</h3>}
      {children}
    </div>
  );
}
