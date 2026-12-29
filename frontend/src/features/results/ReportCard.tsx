/** A report card, ready to print. */
import { useParams } from "react-router-dom";
import { Empty, Load } from "@/app/kit";
import { Bar, Head, Pairs, Paper } from "@/features/printing/Paper";
import { useMeta } from "@/lib/core";

export function ReportCard() {
  const { id } = useParams();
  const { school } = useMeta();
  return <><Bar /><Load<any> path={`/report-card/${id}`}>{(d) => <Paper><Head name={school?.name} /><h1 className="text-2xl font-bold">Report card</h1>
    <Pairs items={[["Student", d.student.name], ["Admission number", d.student.number], ["Class", d.student.section ?? "None"], ["Attendance", d.attendance.percent === null ? "Not recorded" : `${d.attendance.percent}% of ${d.attendance.days} days`]]} />
    {!d.exams.length && <Empty>No results have been published yet.</Empty>}
    {d.exams.map((e: any) => <section key={e.id} className="mt-7 overflow-x-auto"><h2 className="mb-2 text-lg font-bold">{e.name}</h2><table className="w-full text-sm [&_td]:py-2 [&_td]:pr-3 [&_th]:py-2 [&_th]:pr-3 [&_th]:text-left"><thead className="border-b-2 border-slate-300"><tr><th>Subject</th><th>Marks</th><th>Out of</th><th>Grade</th><th>Result</th></tr></thead>
      <tbody className="divide-y divide-slate-200">{e.subjects.map((s: any) => <tr key={s.subject}><td>{s.subject}</td><td>{s.marks ?? "–"}</td><td>{s.max}</td><td>{s.grade}</td><td>{s.passed ? "Pass" : "Fail"}</td></tr>)}</tbody>
      <tfoot className="border-t-2 border-slate-900"><tr><th>Total</th><th>{e.total}</th><th>{e.out_of}</th><th>{e.grade}</th><th>{e.percent}%</th></tr></tfoot></table>
      {e.remarks?.map((r: any, i: number) => <p key={i} className="mt-3 rounded-lg bg-slate-100 p-3 text-sm" translate="no">{r.text}<span className="block text-slate-600">{r.by}</span></p>)}</section>)}</Paper>}</Load></>;
}
