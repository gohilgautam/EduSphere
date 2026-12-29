/** The school administrator's dashboard. */
import { useQuery } from "@tanstack/react-query";
import { ArrowRight, CalendarCheck, CircleDollarSign, FlaskConical, GraduationCap, Send, UserPlus, Users, Wallet } from "lucide-react";
import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api, demo, query } from "@/api";
import { Donut, type Slice } from "@/app/charts";
import { Picker } from "@/app/form";
import { Avatar, Grid, Load, More, None, Panel, Rows, Stats, Status } from "@/app/kit";
import { Button } from "@/components/ui/button";
import { Calendar } from "@/components/ui/calendar";
import type { StatementData } from "@/features/accounting/Statement";
import { locale } from "@/i18n";
import { dayKey, showDay, useCan, useDemo, useListInfo, useMeta, useMoney, useRows } from "@/lib/core";
import { MoneyChart } from "./MoneyChart";
import { useCounts } from "./counts";
import { Page, Toggle, Welcome, Wide } from "./layout";
import { Activity, Announcements, PendingFees } from "./lists";
import { AttendanceTrend, Tasks, type Overview } from "./overview";

const SETUP: [string, string, string, string][] = [
  ["academic_years", "Add the academic year", "/m/academic_years?new=1", "Terms and exams belong to it"], ["classes", "Add classes", "/m/classes?new=1", "For example Grade 5"], ["sections", "Add sections", "/m/classes?tab=sections&new=1", "For example Grade 5 A"],
  ["subjects", "Add subjects", "/m/subjects?new=1", "What each class studies"], ["staff", "Add staff", "/m/staff?new=1", "Teachers and office staff"], ["students", "Add students", "/m/students?new=1", "One at a time, or import a CSV file"],
];

function Setup() {
  const counts = [useRows(SETUP[0][0], { size: 1 }), useRows(SETUP[1][0], { size: 1 }), useRows(SETUP[2][0], { size: 1 }), useRows(SETUP[3][0], { size: 1 }), useRows(SETUP[4][0], { size: 1 }), useRows(SETUP[5][0], { size: 1 })];
  if (counts.some((c) => c.loading || c.error) || counts.every((c) => c.total)) return null;
  return <Panel heading={<>Set up your school<span className="block text-sm font-normal text-muted-foreground">{counts.filter((c) => c.total).length} of {SETUP.length} done</span></>}>
    <ol className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3">{SETUP.map(([key, name, to, why], i) => { const done = !!counts[i].total; return (
      <li key={key}><Link to={to} className="flex h-full items-center gap-3 rounded-xl border p-3 transition-colors hover:border-primary/50 hover:bg-accent"><span className={`grid size-8 shrink-0 place-items-center rounded-full text-sm font-bold ${done ? "bg-emerald-500/15 text-good" : "bg-secondary text-secondary-foreground"}`}>{done ? "✓" : i + 1}</span>
        <span className="min-w-0 flex-1"><b className="block">{name}</b><span className="text-sm text-muted-foreground">{done ? "Done" : why}</span></span><ArrowRight className="size-4 text-muted-foreground" aria-hidden /></Link></li>); })}</ol></Panel>;
}

/** Headline figures: students, teachers, attendance and fees collected this month. */
function Headlines({ d }: { d: Overview }) {
  const { today } = useMeta();
  const can = useCan(), money = useMoney();
  const teachers = useRows("staff", { q: "teacher", status: "active", size: 1 }), start = `${today.slice(0, 8)}01`;
  const path = `/accounting/statement${query({ start, end: today })}`, { data: month } = useQuery({ queryKey: [path], queryFn: () => api.get<StatementData>(path), enabled: can("accounting") });
  const of = (label: string) => d.stats.find((s) => s.label === label)?.value, present = String(of("Present today") ?? ""), fees = month?.income.find((l) => l.category === "Student fees")?.amount ?? 0, due = Number(of("Fees overdue") ?? 0);
  return <Stats items={[
    { label: "Total students", value: Number(of("Active students") ?? 0), icon: GraduationCap, to: "/m/students", note: "Currently enrolled" },
    { label: "Total teachers", value: teachers.total, icon: Users, to: "/m/staff", note: `${Number(of("Active staff") ?? 0).toLocaleString(locale())} staff in total` },
    { label: "Today's attendance", ...(/\d/.test(present) ? { value: parseFloat(present), format: (v: number) => `${present.includes(".") ? v.toFixed(1) : Math.round(v)}%` } : { value: null }), icon: CalendarCheck, to: "/m/student_attendance", note: d.attendance.at(-1)?.date === today ? `${d.attendance.at(-1)!.present.toLocaleString(locale())} of ${d.attendance.at(-1)!.marked.toLocaleString(locale())} present` : "Not taken yet" },
    ...(can("accounting") ? [{ label: "Fees collected this month", value: fees, format: (v: number) => money(v, v >= 1e5), icon: Wallet, to: "/m/payments", note: `${money(due, due >= 1e5)} overdue` }] : [])]} />;
}

function StudentSplit() {
  const [by, setBy] = useState<"Gender" | "Campus">("Gender");
  const g = useCounts("students", "gender", ["female", "male", "other"]), branches = useRows("branches", { size: 4 }), can = useCan();
  const { data } = useQuery({ queryKey: ["/branches/compare"], queryFn: () => api.get<{ branch: string; students: number }[]>("/branches/compare"), enabled: can("branches") && by === "Campus" });
  const colors = ["var(--chart-1)", "var(--chart-2)", "var(--chart-3)", "var(--chart-4)"];
  const slices: Slice[] = by === "Gender" ? ["Girls", "Boys", "Other"].map((name, i) => ({ name, value: g.counts[i], color: colors[i] })).filter((x, i) => i < 2 || x.value) : (data ?? []).slice(0, 4).map((b, i) => ({ name: b.branch, value: b.students, color: colors[i] }));
  return <Donut heading="Student distribution" center="Students" loading={by === "Gender" ? g.loading : !data} data={slices} tools={branches.total > 1 && <Toggle label="Group by" value={by} options={["Gender", "Campus"]} onChange={setBy} />} />;
}

function EventsCard() {
  const go = useNavigate();
  const { today } = useMeta();
  const now = new Date(`${today}T00:00`), [month, setMonth] = useState(new Date(now.getFullYear(), now.getMonth(), 1));
  const inMonth = useRows("events", { size: 100, starts_at__from: month.toISOString(), starts_at__to: new Date(month.getFullYear(), month.getMonth() + 1, 1).toISOString() }), next = useRows("events", { size: 6, sort: "starts_at", starts_at__from: today });
  if (!next.allowed) return null;
  return <Panel heading="Upcoming events" action={<More to="/calendar">Calendar</More>}>
    <Calendar className="mx-auto" onDayClick={(d) => go(`/calendar?day=${dayKey(d)}`)} month={month} onMonthChange={setMonth} modifiers={{ today: now, event: inMonth.items.map((e) => new Date(e.starts_at)) }} modifiersClassNames={{ event: "[&>button]:after:absolute [&>button]:after:bottom-1 [&>button]:after:size-1.5 [&>button]:after:rounded-full [&>button]:after:bg-chart-2" }} />
    <div className="mt-3 border-t pt-3">{next.items.length ? <Rows>{next.items.map((e) => <li key={e.id} className="flex items-center gap-3 py-2 text-sm"><DateChip v={e.starts_at} /><span className="min-w-0"><b className="block truncate font-medium">{e.title}</b><span className="text-muted-foreground">{[new Date(e.starts_at).toLocaleTimeString(locale(), { hour: "numeric", minute: "2-digit" }), e.location].filter(Boolean).join(", ")}</span></span></li>)}</Rows> : <None>No events are planned.</None>}</div></Panel>;
}

const DateChip = ({ v }: { v: string }) => { const d = new Date(v); return <span className="grid w-11 shrink-0 rounded-lg border py-1 text-center leading-tight"><span className="text-[11px] font-medium text-muted-foreground">{d.toLocaleDateString(locale(), { month: "short" })}</span><b className="font-semibold">{d.getDate()}</b></span>; };

function Admissions({ className }: { className?: string }) {
  const r = useRows("applications", { size: 6, sort: "-created_at" });
  if (!r.allowed) return null;
  return <Panel className={className} heading="Recent admissions" action={<More to="/m/admissions" />}>{r.loading ? <None>Loading…</None> : !r.items.length ? <None>No applications yet.</None> : (
    <div className="-mx-5 overflow-x-auto px-5"><table className="w-full text-sm [&_td]:py-2.5 [&_td]:pr-4 [&_th]:pr-4 [&_th]:pb-2 [&_th]:text-left [&_th]:font-medium [&_th]:text-muted-foreground"><thead><tr className="border-b"><th>Applicant</th><th className="max-sm:hidden">Class</th><th className="max-md:hidden">Guardian</th><th className="max-sm:hidden">Applied</th><th>Status</th></tr></thead>
      <tbody className="divide-y">{r.items.map((a) => <tr key={a.id}><td><span className="flex items-center gap-3 font-medium"><Avatar name={a.applicant_name} className="size-8" />{a.applicant_name}</span></td><td className="max-sm:hidden">{a._labels?.class_id ?? "–"}</td><td className="max-md:hidden">{a.guardian_name}</td><td className="whitespace-nowrap max-sm:hidden">{showDay(a.created_at)}</td><td><Status value={a.status} /></td></tr>)}</tbody></table></div>)}</Panel>;
}

function TodaysTimetable() {
  const { today } = useMeta();
  const first = useRows("sections", { size: 1 }), [picked, setPicked] = useState<[number, string?] | null>(null);
  const section = picked?.[0] ?? first.items[0]?.id ?? null, info = useListInfo("sections"), day = new Date(`${today}T00:00:00Z`).toLocaleDateString("en-GB", { weekday: "long", timeZone: "UTC" });
  const name = useQuery({ queryKey: ["options", "sections", "first"], queryFn: () => api.get<{ id: number; label: string }[]>("/r/sections/options"), enabled: !!info }).data?.find((o) => o.id === section)?.label;
  const slots = useRows("timetable_slots", { section_id: section, weekday: day, sort: "start_time", size: 12 }, !!section);
  if (!info || !slots.allowed && !first.loading && section) return null;
  return <Panel heading="Today's timetable" action={<More to="/m/timetables">Week</More>}>
    {section && <Picker key={name ?? "none"} className="mb-3 [&>button:nth-child(2)]:hidden" list="sections" value={section} label={picked?.[1] ?? name} onChange={(id, label) => id && setPicked([id, label])} />}
    {slots.items.length ? <ol className="divide-y text-sm">{slots.items.map((s) => <li key={s.id} className="flex items-center gap-3 py-2"><span className="w-12 shrink-0 text-muted-foreground tabular-nums">{s.start_time.slice(0, 5)}</span><span className="min-w-0 flex-1"><b className="block font-medium">{s._labels?.subject_id}</b><span className="block truncate text-muted-foreground">{s._labels?.staff_id?.replace(/ \(.*/, "")}</span></span><span className="shrink-0 text-muted-foreground">{s._labels?.room_id}</span></li>)}</ol> : <None>{slots.loading ? "Loading…" : `No lessons on ${day}.`}</None>}</Panel>;
}

/** An empty school can look around the demo to see where this is going. */
function TryDemo() {
  const { enter } = useDemo();
  const students = useRows("students", { size: 1 });
  if (demo.role() || !students.allowed || students.loading || students.total) return null;
  return <Panel><div className="flex flex-wrap items-center gap-4"><FlaskConical className="size-6 text-good" aria-hidden /><p className="min-w-60 flex-1"><b className="block font-semibold">Your school has no students yet</b><span className="text-sm text-muted-foreground">See this dashboard with a fictional school of 2,458 students. Your own records stay as they are.</span></p><Button variant="outline" onClick={() => enter("school_admin")}>Open the demo school</Button></div></Panel>;
}

export function SchoolAdmin() {
  return <Page><Welcome photo about="Here is how the school is doing today." quick={[{ to: "/m/students?new=1", label: "Add student", icon: UserPlus, module: "students", action: "create" }, { to: "/m/student_attendance", label: "Take attendance", icon: CalendarCheck, module: "student_attendance", action: "create" }, { to: "/m/fees?tab=invoices&status=unpaid", label: "Record payment", icon: CircleDollarSign, module: "payments", action: "create" }, { to: "/m/notifications?tab=Send", label: "Send message", icon: Send, module: "notifications", action: "create" }]} />
    <TryDemo /><Load<Overview> path="/dashboard">{(d) => <><Headlines d={d} /><Setup />
      <Wide><AttendanceTrend d={d} className="lg:col-span-2" /><StudentSplit /></Wide>
      <Wide><div className="grid content-start gap-5 lg:col-span-2"><MoneyChart /><Admissions /></div><EventsCard /></Wide>
      <Wide><TodaysTimetable /><PendingFees /><Tasks d={d} /></Wide></>}</Load>
    <Grid><Announcements /><Activity /></Grid></Page>;
}
