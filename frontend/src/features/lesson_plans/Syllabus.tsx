/** How much of each subject's plan is finished. */
import { BookOpen } from "lucide-react";
import type { Row } from "@/api";
import { Name } from "@/app/bits";
import { Empty, Load, Records } from "@/app/kit";

export function Syllabus() {
  return <Load<Row[]> path="/syllabus">{(rows) => !rows.length ? <Empty icon={BookOpen}>Add lesson plans to follow progress here.</Empty> : <Records rows={rows} keyOf={(r) => `${r.section}-${r.subject}`} columns={[{ label: "Section", cell: (r) => <Name>{r.section}</Name> }, { label: "Subject", cell: (r) => <span translate="no">{r.subject}</span> },
    { label: "Completed", cell: (r) => { const p = Math.round((100 * r.completed) / r.planned); return <span className="flex items-center gap-3 max-md:justify-end"><span className="h-2 w-28 overflow-hidden rounded-full bg-muted" aria-hidden><i className="block h-full bg-primary" style={{ width: `${p}%` }} /></span><span className="tabular-nums">{p}%</span></span>; } },
    { label: "Lessons", num: true, cell: (r) => `${r.completed} / ${r.planned}` }, { label: "Behind", num: true, cell: (r) => r.behind ? <span className="font-semibold text-bad">{r.behind}</span> : 0 }]} />}</Load>;
}
