import "./globals.css";
import Navbar from "../components/Navbar";

export const metadata = {
  title: "IELTS AI Coach",
  description: "IELTS training system",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" suppressHydrationWarning>
      <body suppressHydrationWarning>
        <Navbar />
        <main className="app-main">{children}</main>
      </body>
    </html>
  );
}