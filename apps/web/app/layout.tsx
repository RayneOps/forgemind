import type { Metadata } from "next";
import "./globals.css";
import "./studio.css";
import "./builder.css";

export const metadata: Metadata = {
  title: "ForgeMind AI — Engineering Workstation",
  description: "AI-native multidisciplinary engineering platform",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" suppressHydrationWarning>
      <head>
        <script
          dangerouslySetInnerHTML={{
            __html:
              "try{document.documentElement.dataset.theme=localStorage.getItem('forge-theme')||'light'}catch{}",
          }}
        />
      </head>
      <body className="antialiased">{children}</body>
    </html>
  );
}
