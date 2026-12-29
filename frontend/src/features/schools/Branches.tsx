/** Comparing branches. */
import { Empty, Load, Records } from "@/app/kit";
import { useMoney } from "@/lib/core";

export function Branches() {
  const money = useMoney();
  return <Load<any[]> path="/branches/compare">{(rows) => !rows.length ? <Empty>Add a branch to compare campuses.</Empty> : <Records rows={rows} keyOf={(r) => r.branch} columns={[
    { label: "Branch", cell: (r) => <span className="font-semibold">{r.branch}</span> }, { label: "Students", num: true, cell: (r) => r.students }, { label: "Staff", num: true, cell: (r) => r.staff },
    { label: "Attendance, 30 days", num: true, cell: (r) => r.attendance === null ? "–" : `${r.attendance}%` }, { label: "Fees outstanding", num: true, cell: (r) => r.outstanding === null ? "–" : money(r.outstanding) }]} />}</Load>;
}
