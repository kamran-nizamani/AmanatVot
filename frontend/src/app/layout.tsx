import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "AmanatVote — Trust in Identity. Privacy in Every Vote.",
  description:
    "A research prototype exploring biometric-gated eligibility, anonymous voting credentials and independently auditable election records.",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
