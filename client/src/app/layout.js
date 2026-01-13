import { Geist, Geist_Mono } from "next/font/google";
import "./globals.css";
import SampleQueryProvider from "../components/SampleQueryProvider";
import GlobalSyncIndicator from "../components/notion/GlobalSyncIndicator";

const geistSans = Geist({
  variable: "--font-geist-sans",
  subsets: ["latin"],
});

const geistMono = Geist_Mono({
  variable: "--font-geist-mono",
  subsets: ["latin"],
});

export const metadata = {
  title: "MindBridge",
  description: "AI 기반 영상 분석 및 지식 관리 서비스",
};

export default function RootLayout({ children }) {
  return (
    <html lang="en">
      <body
        className={`${geistSans.variable} ${geistMono.variable} antialiased`}
      >
        <SampleQueryProvider>
          <GlobalSyncIndicator />
          {children}
        </SampleQueryProvider>
      </body>
    </html>
  );
}
