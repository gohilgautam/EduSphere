import { ArrowLeft, Printer } from "lucide-react";
import type { ReactNode } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { Empty, Load } from "@/app/kit";
import { Button } from "@/components/ui/button";
import { useMeta } from "@/lib/core";
import { cn } from "@/lib/utils";

const Bar = () => { const go = useNavigate(); return <div className="no-print mb-5 flex justify-between"><Button variant="outline" onClick={() => go(-1)}><ArrowLeft />Back</Button><Button onClick={() => print()}><Printer />Print or save as PDF</Button></div>; };
/** Always light, because it represents paper. */
const Paper = ({ children, card }: { children: ReactNode; card?: boolean }) => <article className={cn("soft mx-auto rounded-2xl border border-slate-200 bg-white text-slate-900 print:border-0 print:shadow-none", card ? "max-w-sm p-6 print:border" : "max-w-3xl p-6 sm:p-10")}>{children}</article>;
const Head = ({ name, about, logo }: { name?: string; about?: string; logo?: string | null }) => <header className="mb-6 flex items-center gap-4 border-b-4 border-blue-700 pb-4">{logo && <img src={logo} alt="" className="h-14" />}<div><p className="text-xl font-bold">{name}</p>{about && <p className="text-sm text-slate-600">{about}</p>}</div></header>;
const Pairs = ({ items }: { items: [string, ReactNode][] }) => <dl className="my-5 divide-y divide-slate-200">{items.map(([k, v]) => <div key={k} className="grid grid-cols-2 gap-4 py-2"><dt className="text-slate-600">{k}</dt><dd className="font-medium">{v}</dd></div>)}</dl>;

export function PrintPage() {
  const { kind, id } = useParams();
  return <><Bar /><Load<any> path={`/print/${kind}/${id}`}>{(d) => <Paper card={d.layout === "card"}><Head name={d.school.name} about={[d.school.motto, d.school.address].filter(Boolean).join(" · ")} logo={d.school.logo_url} />
    <h1 className="text-2xl font-bold">{d.title}</h1>{d.number && <p className="text-slate-600">No. {d.number}</p>}{d.body && <p className="my-6 text-lg leading-relaxed">{d.body}</p>}<Pairs items={d.fields} />
    {kind === "certificates" && <footer className="mt-20 ml-auto w-52 border-t border-slate-900 pt-1 text-center text-sm">Authorised signature</footer>}</Paper>}</Load></>;
}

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
