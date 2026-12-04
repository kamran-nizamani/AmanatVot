import "./globals.css";
import { Navbar } from "@/components/Navbar";
import { AuthProvider } from "@/lib/auth";

export const metadata = {
  title: "AmanatVote — Privacy-Preserving Auditable E-Voting Research Platform",
  description: "Biometric-gated, blind-credential, timing-aware, Merkle-auditable campus voting research prototype.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        <AuthProvider>
          <Navbar />
          <main className="mx-auto max-w-6xl px-4 py-8 sm:px-6">{children}</main>
          <footer className="mx-auto max-w-6xl px-4 pb-10 text-xs text-slate-500 sm:px-6">
            Research prototype. Not certified for statutory elections; no coercion-resistance or receipt-freeness claims.
          </footer>
        </AuthProvider>
      </body>
    </html>
  );
}
