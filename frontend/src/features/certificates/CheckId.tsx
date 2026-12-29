/** What staff see after scanning a card. */
import { useParams } from "react-router-dom";
import type { Row } from "@/api";
import { Avatar, Facts, Load, Panel, Status } from "@/app/kit";

export function CheckId() {
  const { code } = useParams();
  return <div className="mx-auto max-w-lg"><h1 className="mb-5 text-2xl font-semibold">Student ID check</h1><Load<Row> path={`/id-card/${code}`}>{(s) => <Panel><div className="mb-4 flex items-center gap-4"><Avatar name={s.name} photo={s.photo} className="size-16 text-lg" /><h2 className="flex-1 text-xl font-semibold" translate="no">{s.name}</h2><Status value={s.status} /></div>
    <Facts items={[["Admission number", s.number], ["Section", s.section ?? "–"]]} /></Panel>}</Load></div>;
}
