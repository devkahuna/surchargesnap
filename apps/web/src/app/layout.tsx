import type { Metadata } from "next";
import { Plus_Jakarta_Sans, Inter, JetBrains_Mono } from "next/font/google";
import "./globals.css";

const jakarta = Plus_Jakarta_Sans({
  subsets: ["latin"],
  weight: ["700", "800"],
  variable: "--font-jakarta",
});

const inter = Inter({
  subsets: ["latin"],
  weight: ["400", "500", "600"],
  variable: "--font-inter",
});

const jetbrains = JetBrains_Mono({
  subsets: ["latin"],
  weight: ["400", "600"],
  variable: "--font-jetbrains",
});

export const metadata: Metadata = {
  metadataBase: new URL("https://surchargesnap.xyz"),
  title: "SurchargeSnap — Forensic Carrier & 3PL Audit OS",
  description: "Audit every inch. Keep every point. AI-Native Carrier & 3PL Margin Protection for Mid-Market E-Commerce.",
  openGraph: {
    title: "SurchargeSnap — Forensic Carrier & 3PL Audit OS",
    description: "Audit every inch. Keep every point. AI-Native Carrier & 3PL Margin Protection for Mid-Market E-Commerce.",
    url: "https://surchargesnap.xyz",
    siteName: "SurchargeSnap",
    type: "website",
  },
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className={`${jakarta.variable} ${inter.variable} ${jetbrains.variable}`}>
      <body className="min-h-screen bg-[#F7F6F2] text-[#11161C] selection:bg-[#0B4F3F] selection:text-white">
        {children}
      </body>
    </html>
  );
}
