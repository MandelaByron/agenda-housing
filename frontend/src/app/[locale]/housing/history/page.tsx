import { Suspense } from "react";
import History from "@/components/housing/history";
export default function Page() {
  return (
    <Suspense fallback={<p>Loading scrape history…</p>}>
      <History />
    </Suspense>
  );
}
