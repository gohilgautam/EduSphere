/** One student or staff member: details, attendance, results, fees and more, limited to what this role may see. */
import { useQuery } from "@tanstack/react-query";
import { BookOpen, CalendarDays, FileText, LibraryBig, Mail, Phone, UsersRound, Wallet } from "lucide-react";
import { Link, useParams } from "react-router-dom";
import { api, type Row } from "@/api";
import { Bars, Ring } from "@/app/charts";
import { Avatar, Empty, Facts, Grid, Line, Loading, More, None, Panel, Rows, Status, Value } from "@/app/kit";
import { Button } from "@/components/ui/button";
import { showDate, showDay, title, useCan, useListInfo, useMoney, useRows } from "@/lib/core";

export default function Person() {
  const { kind = "", id = "" } = useParams();
  const key = kind === "staff" ? "staff" : "students";
  const { items, loading, error, allowed } = useRows(key, { id, size: 1 });
  if (loading) return <Loading />;
  const p = items[0];
  if (!allowed || !p) return <Empty icon={UsersRound}>{error?.message ?? "This record doesn't exist, or your role can't open it."}</Empty>;
  return key === "staff" ? <Staff p={p} /> : <Student p={p} />;
}

function Head({ p, about, children }: { p: Row; about: string; children?: React.ReactNode }) {
  return <Panel className="mb-5"><div className="flex flex-wrap items-center gap-5"><Avatar name={p.full_name} photo={p._photo} className="size-20 text-2xl" />
    <div className="min-w-52 flex-1"><div className="flex flex-wrap items-center gap-3"><h1 className="text-xl font-semibold sm:text-2xl">{p.full_name}</h1><Status value={p.status} /></div><p className="mt-0.5 text-muted-foreground">{about}</p>
      <div className="mt-2 flex flex-wrap gap-x-5 gap-y-1 text-sm text-muted-foreground">{p.phone && <span className="inline-flex items-center gap-1.5"><Phone className="size-4" aria-hidden />{p.phone}</span>}{p.email && <a href={`mailto:${p.email}`} className="inline-flex items-center gap-1.5 hover:underline"><Mail className="size-4" aria-hidden />{p.email}</a>}</div></div>
    <div className="flex flex-wrap items-center gap-3">{children}</div></div></Panel>;
}

function Details({ list, p }: { list: string; p: Row }) {
  const info = useListInfo(list)!;
  return <Panel heading="Details"><Facts items={info.list.fields.filter((f) => !["full_name", "status", "user_id"].includes(f.name)).map((f) => [f.label, <Value field={f} row={p} />])} /></Panel>;
}

function Student({ p }: { p: Row }) {
  const can = useCan(), money = useMoney();
  const { data: card } = useQuery({ queryKey: [`/report-card/${p.id}`], queryFn: () => api.get<any>(`/report-card/${p.id}`), enabled: can("results"), retry: false });
  const guardians = useRows("guardians", { student_id: p.id }), invoices = useRows("invoices", { student_id: p.id, sort: "-due_date" }), loans = useRows("loans", { student_id: p.id, size: 5 }), away = useRows("student_attendance", { student_id: p.id, size: 8, sort: "-date" });
  const exam = card?.exams.at(-1);
  return <><Head p={p} about={[p._labels?.section_id, p.admission_no].filter(Boolean).join(", ")}>
      {card && <Ring size={92} value={card.attendance.percent === null ? null : Math.round(card.attendance.percent)} label="Present" />}{exam && <Ring size={92} value={Math.round(exam.percent)} label="Exam" />}
      {can("results") && <Button variant="outline" asChild><Link to={`/report/${p.id}`}><FileText />Report card</Link></Button>}</Head>
    <Grid><Details list="students" p={p} />
      <div className="grid content-start gap-5">
        {guardians.allowed && <Panel heading="Family">{guardians.items.length ? <Rows>{guardians.items.map((g) => <li key={g.id} className="flex items-center gap-3 py-3 first:pt-0 last:pb-0"><Avatar name={g.name} /><span className="min-w-0 flex-1"><span className="block font-medium">{g.name}</span><span className="block text-sm text-muted-foreground">{[title(g.relationship ?? "guardian"), g.phone].filter(Boolean).join(", ")}</span></span></li>)}</Rows> : <None>No guardian has been added.</None>}</Panel>}
        {invoices.allowed && <Panel heading="Fees" action={<More to="/m/fees" />}>{invoices.items.length ? <Rows>{invoices.items.map((i) => <Line key={i.id} icon={Wallet} main={i.title} sub={`${money(i.paid)} paid of ${money(i.amount - i.discount)}, due ${showDate(i.due_date)}`}><Status value={i.status} /></Line>)}</Rows> : <None>No invoices.</None>}</Panel>}
        {away.allowed && <Panel heading="Recent attendance">{away.items.length ? <div className="flex flex-wrap gap-2">{away.items.map((a) => <Status key={a.id} value={a.status}>{showDay(a.date)}: {title(a.status)}</Status>)}</div> : <None>No attendance recorded.</None>}</Panel>}</div>
      {exam && <Bars heading={exam.name} about={`${exam.total} of ${exam.out_of} marks, grade ${exam.grade}`} x="subject" data={exam.subjects.map((s: any) => ({ subject: s.subject, percent: Math.round((100 * (s.marks ?? 0)) / s.max) }))} series={[{ key: "percent", name: "Marks", color: "var(--chart-1)" }]} format={(v) => `${Math.round(v)}%`} />}
      {loans.allowed && <Panel heading="Library loans">{loans.items.length ? <Rows>{loans.items.map((l) => <Line key={l.id} icon={LibraryBig} main={l._labels?.book_id} sub={`Due ${showDate(l.due_on)}`}><Status value={l.returned_on ? "received" : "pending"}>{l.returned_on ? "Returned" : "On loan"}</Status></Line>)}</Rows> : <None>No books borrowed.</None>}</Panel>}</Grid></>;
}

function Staff({ p }: { p: Row }) {
  const teaches = useRows("teaching_assignments", { staff_id: p.id, size: 12 }), week = useRows("timetable_slots", { staff_id: p.id, size: 200 }), leave = useRows("leave_requests", { staff_id: p.id, size: 5 }), seen = useRows("staff_attendance", { staff_id: p.id, size: 8, sort: "-date" });
  const days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"];
  return <><Head p={p} about={[p.position, p.employee_no].filter(Boolean).join(", ")} />
    <Grid><Details list="staff" p={p} />
      <div className="grid content-start gap-5">
        {teaches.allowed && <Panel heading="Classes">{teaches.items.length ? <Rows>{teaches.items.map((t) => <Line key={t.id} icon={BookOpen} main={t._labels?.section_id} sub={t._labels?.subject_id} />)}</Rows> : <None>No classes assigned.</None>}</Panel>}
        {seen.allowed && <Panel heading="Recent attendance">{seen.items.length ? <div className="flex flex-wrap gap-2">{seen.items.map((a) => <Status key={a.id} value={a.status}>{showDay(a.date)}: {title(a.status)}</Status>)}</div> : <None>No attendance recorded.</None>}</Panel>}
        {leave.allowed && <Panel heading="Leave">{leave.items.length ? <Rows>{leave.items.map((l) => <Line key={l.id} icon={CalendarDays} main={`${title(l.kind)} leave`} sub={`${showDay(l.start_date)} to ${showDate(l.end_date)}`}><Status value={l.status} /></Line>)}</Rows> : <None>No leave requests.</None>}</Panel>}</div>
      {week.items.length > 0 && <Bars className="lg:col-span-2" heading="Lessons each day" x="day" data={days.map((d) => ({ day: d.slice(0, 3), lessons: week.items.filter((s) => s.weekday === d).length }))} series={[{ key: "lessons", name: "Lessons", color: "var(--chart-1)" }]} />}</Grid></>;
}
