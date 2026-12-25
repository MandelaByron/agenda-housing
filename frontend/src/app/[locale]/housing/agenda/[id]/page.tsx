import { Suspense } from "react";
import AgendaDetail from "@/components/housing/agenda-detail";

export default async function Page({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  return (
    <Suspense fallback={<p>Loading agenda item…</p>}>
      <AgendaDetail id={id} />
    </Suspense>
  );
}
