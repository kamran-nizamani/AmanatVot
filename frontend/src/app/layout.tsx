import "./globals.css";
import { Navbar } from "@/components/Navbar";

export const metadata = {
  title: "AmanatVote — Privacy-Preserving Auditable E-Voting Research Platform",
  description: "Biometric-gated, blind-credential, timing-aware, Merkle-auditable campus voting prototype.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        <Navbar />
        <main className="mx-auto max-w-6xl px-6 py-8">{children}</main>
      </body>
    </html>
  );
}
