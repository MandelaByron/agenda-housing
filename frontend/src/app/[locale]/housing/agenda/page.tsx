import { Suspense } from "react";
import AgendaList from "@/components/housing/agenda-list";

export default function Page() {
  return (
    <Suspense fallback={<p>Loading agenda items…</p>}>
      <AgendaList />
    </Suspense>
  );
}
