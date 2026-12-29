/** Students with low attendance or marks. */
import { ShieldCheck } from "lucide-react";
import { Link } from "react-router-dom";
import type { Row } from "@/api";
import { Name } from "@/app/bits";
import { Empty, Hint, Load, Records } from "@/app/kit";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";

export function NeedsHelp() {
  return <Load<Row[]> path="/support">{(rows) => <><Hint>Attendance below 75% over 60 days, or average published marks below 40%.</Hint>{!rows.length ? <Empty icon={ShieldCheck}>No students are below these levels.</Empty> : <Records rows={rows} keyOf={(r) => r.id} columns={[
    { label: "Student", cell: (r) => <Name>{r.name}</Name> }, { label: "Section", cell: (r) => <span translate="no">{r.section ?? "–"}</span> }, { label: "Attendance", num: true, cell: (r) => <span className={cn(r.low_attendance && "font-semibold text-bad")}>{r.attendance === null ? "–" : `${r.attendance}%`}</span> }, { label: "Marks", num: true, cell: (r) => <span className={cn(r.low_marks && "font-semibold text-bad")}>{r.marks === null ? "–" : `${r.marks}%`}</span> },
    { label: "Actions", actions: true, cell: (r) => <Button size="sm" variant="outline" asChild><Link to={`/progress/${r.id}`}>Progress</Link></Button> }]} />}</>}</Load>;
}
