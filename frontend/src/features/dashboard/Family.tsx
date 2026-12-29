/** The dashboard for parents and students. */
import { BookOpenCheck, CalendarDays, ClipboardList, FileText, GraduationCap, IdCard, TrendingUp, Wallet } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router-dom";
import type { Row } from "@/api";
import { Bars, Ring } from "@/app/charts";
import { Act, Empty, Grid, Line, Load, More, None, Panel, Rows, Status } from "@/app/kit";
import { Button } from "@/components/ui/button";
import { Tabs, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { payOnline } from "@/features/payments/payOnline";
import { Slot } from "@/features/timetables/Week";
import { Waiting } from "@/features/todo/todo";
import { showDate, showTime, useMeta, useMoney, useRun } from "@/lib/core";
import { Page, Welcome } from "./layout";
import { Upcoming } from "./lists";

const plural = (n: number) => `${n} ${n === 1 ? "day" : "days"}`;

function ChildPage({ c, day }: { c: any; day: string }) {
  const { user, online_payments } = useMeta();
  const money = useMoney(), run = useRun();
  const exam = c.exams[0], due = (c.invoices ?? []).reduce((t: number, i: Row) => t + i.amount - i.discount - i.paid, 0);
  return <div className="grid gap-5">
    <Panel><div className="flex flex-wrap items-center gap-6"><Ring value={c.attendance.percent === null ? null : Math.round(c.attendance.percent)} label="Attendance" />{exam && <Ring value={Math.round(exam.percent)} label="Latest exam" />}
      <div className="min-w-48 flex-1"><h2 className="text-xl font-bold">{c.student.name}</h2><p className="text-muted-foreground">{[c.student.section, c.student.number].filter(Boolean).join(", ")}</p>
        <p className="mt-2 text-sm text-muted-foreground">Absent {plural(c.attendance.absent ?? 0)}, late {plural(c.attendance.late ?? 0)}</p></div>
      {exam && <div className="flex flex-wrap gap-2"><Button variant="outline" asChild><Link to={`/progress/${c.id}`}><TrendingUp />Progress</Link></Button><Button variant="outline" asChild><Link to={`/report/${c.id}`}><FileText />Report card</Link></Button></div>}</div></Panel>
    <Grid><Waiting /><Panel heading={`${day}'s lessons`} action={<More to="/m/timetables">Week</More>}>{c.today.length ? <div className="grid gap-2">{c.today.map((s: Row) => <Slot key={s.id} slot={s} />)}</div> : <None>No lessons today.</None>}</Panel>
      <Panel heading="Homework" action={<More to="/m/homework" />}>{c.homework.length ? <Rows>{c.homework.map((h: Row) => <Line key={h.id} icon={ClipboardList} main={h.title} sub={`${h._labels?.subject_id}, due ${showTime(h.due_at)}`}>{h.submitted ? <Status value="received">Handed in</Status> : user.role === "student" ? <Button size="sm" variant="outline" asChild><Link to="/m/homework">Hand in</Link></Button> : <Status value="pending">To do</Status>}</Line>)}</Rows> : <None>No homework due.</None>}</Panel>
      <Bars heading={exam ? exam.name : "Results"} about={exam && `${exam.total} of ${exam.out_of} marks, grade ${exam.grade}`} x="subject" data={(exam?.subjects ?? []).map((s: any) => ({ subject: s.subject, percent: Math.round((100 * (s.marks ?? 0)) / s.max) }))} series={[{ key: "percent", name: "Marks", color: "var(--chart-1)" }]} format={(v) => `${Math.round(v)}%`} />
      {c.invoices && <Panel heading="Fees due" action={<b className="tabular-nums">{money(due)}</b>}>{c.invoices.length ? <Rows>{c.invoices.map((i: Row) => { const left = i.amount - i.discount - i.paid; return <Line key={i.id} icon={Wallet} main={i.title} sub={`Due ${showDate(i.due_date)}`}>
        {online_payments ? <Act size="sm" onClick={() => run(() => payOnline(i.id), (r) => `Paid. Receipt ${r.receipt_no}`)}>Pay {money(left)}</Act> : <b className="tabular-nums">{money(left)}</b>}</Line>; })}</Rows> : <None>Nothing is due.</None>}</Panel>}<Upcoming /></Grid></div>;
}

export function Family() {
  const { user } = useMeta();
  const [at, setAt] = useState("0");
  const student = user.role === "student";
  return <Page><Welcome about={student ? "Your lessons, homework and results." : "How your children are doing at school."} quick={[{ to: "/m/homework", label: "Homework", icon: ClipboardList, module: "homework" }, { to: "/m/results", label: "Results", icon: BookOpenCheck, module: "results" }, { to: "/m/fees", label: "Fees", icon: Wallet, module: "fees" },
    { to: "/m/student_leave?new=1", label: "Ask for leave", icon: CalendarDays, module: "student_leave", action: "create" }, { to: "/m/certificates", label: "Digital ID", icon: IdCard, module: "certificates" }]} />
    <Load<any> path="/portal">{(d) => !d.children.length ? <Empty icon={GraduationCap}>No student record is linked to this account yet. Ask the school office to link it.</Empty> : <>
      {d.children.length > 1 && <Tabs value={at} onValueChange={setAt}><TabsList>{d.children.map((c: any, i: number) => <TabsTrigger key={c.id} value={String(i)}>{c.student.name}</TabsTrigger>)}</TabsList></Tabs>}
      <ChildPage key={at} c={d.children[Number(at)] ?? d.children[0]} day={d.day} /></>}</Load></Page>;
}
