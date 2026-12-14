import type { Metadata } from "next";
import type { ReactNode } from "react";
import "./style.css";

export const metadata: Metadata = {
  title: "ShelfPilot | Store operations",
  description: "Review shelf scans and coordinate restocking work.",
  referrer: "no-referrer",
};

export default function Layout({ children }: { children: ReactNode }) {
  return <html lang="en"><body>{children}</body></html>;
}
