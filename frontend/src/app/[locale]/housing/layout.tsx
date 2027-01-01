import type { Metadata } from "next";
import { cookies } from "next/headers";
import { HousingShell } from "@/components/housing/shell";
import "./housing.css";

export const metadata: Metadata = {
  title: { absolute: "Housing Agenda Tracker" },
  description: "Track housing-related municipal agenda items and manage monitoring sources.",
  robots: { index: false, follow: false },
  icons: {
    icon: [{ url: "/housing/mark.svg", type: "image/svg+xml", sizes: "any" }],
    apple: [{ url: "/housing/mark.png", sizes: "180x180", type: "image/png" }],
  },
};

export default async function HousingLayout({ children }: { children: React.ReactNode }) {
  const cookieStore = await cookies();
  const sidebarCollapsed = cookieStore.get("housing_sidebar")?.value === "collapsed";
  return <HousingShell initialCollapsed={sidebarCollapsed}>{children}</HousingShell>;
}
