/** One home page per role. Every number comes from the server and respects what that role may see. */
import { useQueries, useQuery } from "@tanstack/react-query";
import {
  AlertTriangle, ArrowRight, BedDouble, BookOpen, BookOpenCheck, Building2, Bus, CalendarCheck, CalendarDays, CircleDollarSign, ClipboardCheck, ClipboardList, DoorOpen, FlaskConical,
  FileText, GraduationCap, IdCard, LibraryBig, LogIn, Megaphone, Route as RouteIcon, School, Send, ShieldCheck, TrendingUp, UserPlus, Users, Wallet, type LucideIcon,
} from "lucide-react";
import { useState, type ComponentType, type ReactNode } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api, demo, query, type Row } from "@/api";
import campus from "@/assets/photos/campus.jpg";
import { Bars, Donut, Ring, Trend, type Slice } from "@/app/charts";
import { Picker } from "@/app/form";
import { Avatar, Empty, Grid, Line, Load, Modal, More, None, Panel, Rows, Stats, Status, type StatItem } from "@/app/kit";
import { Button } from "@/components/ui/button";
import { Calendar } from "@/components/ui/calendar";
import { Tabs, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { locale } from "@/i18n";
import { ROLES } from "@/lib/catalog";
import { dayKey, showDate, showDay, showTime, title, useCan, useDemo, useListInfo, useMeta, useMoney, useAllRows, useRows, useRun, useYear } from "@/lib/core";
import { cn } from "@/lib/utils";
import { LiveBuses, MarkSheet, payOnline, Slot, type StatementData } from "./panels";
import { Act } from "@/app/kit";
import { Waiting } from "./classroom";

type Quick = { to: string; label: string; icon: LucideIcon; module: string; action?: string };

/** Greeting, date and the few things this role does most. Leaders also see the campus. */
function Welcome({ about, quick = [], photo }: { about: string; quick?: Quick[]; photo?: boolean }) {
  const { user, today } = useMeta();
  const can = useCan();
  const hour = new Date().getHours();
  const day = new Date(`${today}T00:00:00Z`).toLocaleDateString(locale(), { weekday: "long", day: "numeric", month: "long", year: "numeric", timeZone: "UTC" });
  const actions = quick.filter((x) => can(x.module, x.action ?? "view"));
  return (
    <section className={cn("relative overflow-hidden rounded-xl", photo ? "bg-[#0c1b36] text-white" : "")}>
      {photo && <><img src={campus} alt="" className="absolute inset-y-0 right-0 h-full w-full object-cover object-[50%_42%] sm:w-3/5" /><div aria-hidden className="absolute inset-0 bg-[#0c1b36]/80 sm:bg-transparent sm:bg-linear-to-r sm:from-[#0c1b36] sm:from-42% sm:to-[#0c1b36]/10" /></>}
      <div className={cn("relative", photo && "p-5 sm:p-7")}>
        <p className={cn("text-sm", photo ? "text-slate-200" : "text-muted-foreground")}>{day}</p>
        <h1 className="mt-1 text-2xl font-semibold sm:text-[1.75rem]">{hour < 12 ? "Good morning" : hour < 17 ? "Good afternoon" : "Good evening"}, {user.name}</h1>
        <p className={cn("mt-1 max-w-xl", photo ? "text-slate-200" : "text-muted-foreground")}>{about}</p>
        {actions.length > 0 && <div className="mt-4 flex flex-wrap gap-2">{actions.map((x, i) => (
          <Button key={x.label} asChild variant={i ? "outline" : "default"} className={photo ? (i ? "border-white/25 bg-[#0c1b36]/75 text-white hover:bg-white/15 hover:text-white dark:bg-[#0c1b36]/75" : "bg-white text-[#0c1b36] hover:bg-slate-100") : i ? "bg-card" : ""}><Link to={x.to}><x.icon />{x.label}</Link></Button>))}</div>}
      </div>
    </section>
  );
}
const Page = ({ children }: { children: ReactNode }) => <div className="grid grid-cols-1 gap-5">{children}</div>;
const Wide = ({ children }: { children: ReactNode }) => <div className="grid grid-cols-1 gap-5 lg:grid-cols-2 xl:grid-cols-3">{children}</div>;

// --- Shared data ---
type Overview = { stats: { label: string; value: number | string; money?: boolean; module?: string }[]; tasks: { module: string; count: number; text: string }[]; attendance: { date: string; marked: number; present: number }[] };
const STAT_ICONS: Record<string, LucideIcon> = { "Active students": GraduationCap, "Active staff": Users, "Present today": CalendarCheck, "Fees outstanding": Wallet, "Fees overdue": AlertTriangle, Schools: School, Accounts: Users };

function OverviewStats({ d }: { d: Overview }) {
  const money = useMoney();
  return <Stats items={d.stats.map((s): StatItem => ({ label: s.label, icon: STAT_ICONS[s.label] ?? School, to: s.module && `/m/${s.module}`,
    ...(typeof s.value === "string" && s.value.endsWith("%") ? { value: parseFloat(s.value), format: (v: number) => `${s.value.toString().includes(".") ? v.toFixed(1) : Math.round(v)}%` } : { value: s.value, format: s.money ? (v: number) => money(v, v >= 1e5) : undefined }) }))} />;
}
const Tasks = ({ d }: { d: Overview }) => <Panel heading="Waiting for you">{d.tasks.length ? <Rows>{d.tasks.map((t) => (
  <Line key={t.text} icon={ClipboardCheck} main={<Link className="hover:underline" to={`/m/${t.module}`}>{title(t.text)}</Link>}><b className="rounded-full bg-secondary px-2.5 py-0.5 text-sm text-secondary-foreground">{t.count}</b></Line>))}</Rows> : <None>Nothing is waiting.</None>}</Panel>;
const Toggle = <T extends string>({ value, options, onChange, label }: { value: T; options: readonly T[]; onChange: (v: T) => void; label: string }) => <span role="group" aria-label={label} className="flex rounded-lg bg-muted p-0.5">{options.map((o) => (
  <button key={o} type="button" aria-pressed={o === value} onClick={() => onChange(o)} className={cn("rounded-md px-2.5 py-1 text-xs font-medium focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none", o === value ? "bg-card shadow-sm" : "text-muted-foreground hover:text-foreground")}>{o}</button>))}</span>;
function AttendanceTrend({ d, className }: { d: Overview; className?: string }) {
  const [span, setSpan] = useState<"1 week" | "2 weeks">("2 weeks");
  const data = d.attendance.slice(span === "1 week" ? -6 : 0).map((a) => ({ day: showDay(a.date), percent: Math.round((1000 * a.present) / a.marked) / 10 }));
  const low = Math.max(0, Math.floor((Math.min(100, ...data.map((x) => x.percent)) - 3) / 5) * 5);
  return <Trend className={className} heading="Student attendance" about={`Present or late. The scale starts at ${low}%.`} x="day" dataKey="percent" name="Attendance" domain={[low, 100]} format={(v) => `${v}%`} data={data} tools={<Toggle label="Period" value={span} options={["1 week", "2 weeks"]} onChange={setSpan} />} />;
}

/** How many records a list has for each value of one field. */
function useCounts(key: string, field: string, values: string[]) {
  const allowed = !!useListInfo(key);
  const r = useQueries({ queries: values.map((v) => { const path = `/r/${key}${query({ [field]: v, size: 1 })}`; return { queryKey: ["list", key, path], queryFn: () => api.get<{ total: number }>(path), enabled: allowed }; }) });
  return { allowed, loading: allowed && r.some((x) => x.isPending), counts: r.map((x) => x.data?.total ?? 0) };
}
const TONE = { good: "var(--good)", warn: "var(--chart-3)", bad: "var(--bad)", a: "var(--chart-1)", b: "var(--chart-1)", c: "var(--chart-4)", idle: "var(--muted-foreground)" };
function CountDonut({ heading, list, field, slices, center }: { heading: string; list: string; field: string; slices: [string, string, string][]; center: string }) {
  const { allowed, loading, counts } = useCounts(list, field, slices.map((s) => s[0]));
  return allowed ? <Donut heading={heading} center={center} loading={loading} data={slices.map(([, name, color], i): Slice => ({ name, color, value: counts[i] }))} /> : null;
}
const InvoiceDonut = () => <CountDonut heading="Invoices" center="Invoices" list="invoices" field="status" slices={[["paid", "Paid", TONE.good], ["part paid", "Part paid", TONE.a], ["unpaid", "Unpaid", TONE.warn]]} />;
const PapersDonut = () => <CountDonut heading="Exam papers" center="Papers" list="exam_papers" field="status" slices={[["draft", "Marks not in", TONE.idle], ["submitted", "Waiting for approval", TONE.warn], ["approved", "Approved", TONE.b], ["published", "Published", TONE.good]]} />;

function MoneyChart({ className }: { className?: string }) {
  const { today } = useMeta();
  const { year, past } = useYear();
  const can = useCan(), money = useMoney();
  const [y, mth] = (past ? year!.end_date : today).split("-").map(Number);
  const months = Array.from({ length: 6 }, (_, i) => { const a = new Date(y, mth - 6 + i, 1), b = new Date(y, mth - 5 + i, 0); return { name: a.toLocaleDateString(locale(), { month: "short" }), start: dayKey(a), end: dayKey(b) }; });
  const allowed = can("accounting");
  const r = useQueries({ queries: months.map((x) => { const path = `/accounting/statement${query({ start: x.start, end: x.end })}`; return { queryKey: [path], queryFn: () => api.get<StatementData>(path), enabled: allowed, staleTime: 60_000 }; }) });
  if (!allowed) return null;
  const data = months.map((x, i) => ({ month: x.name, income: r[i].data?.total_income ?? 0, expense: r[i].data?.total_expense ?? 0 }));
  return <Bars className={className} heading="Income and expenses" about={past ? `Last 6 months of ${year!.name}` : "Last 6 months"} x="month" loading={r.some((x) => x.isPending)} data={data.some((d) => d.income || d.expense) ? data : []} format={(v) => money(v)} axisFormat={(v) => money(v, true)}
    series={[{ key: "income", name: "Income", color: "var(--chart-1)" }, { key: "expense", name: "Expenses", color: "var(--chart-2)" }]} />;
}

function Upcoming() {
  const { today } = useMeta();
  const events = useRows("events", { size: 4, sort: "starts_at", starts_at__from: today }), news = useRows("announcements", { size: 3 });
  if (!events.allowed) return null;
  return <Panel heading="Coming up" action={<More to="/calendar">Calendar</More>}>
    {events.loading || news.loading ? <None>Loading…</None> : !events.items.length && !news.items.length ? <None>No events or announcements yet.</None> : <Rows>
      {events.items.map((e) => <Line key={`e${e.id}`} icon={CalendarDays} main={e.title} sub={[showTime(e.starts_at), e.location].filter(Boolean).join(", ")} />)}
      {news.items.map((a) => <Line key={`a${a.id}`} icon={Megaphone} main={a.title} sub={a.body.length > 90 ? `${a.body.slice(0, 90)}…` : a.body} />)}</Rows>}</Panel>;
}
/** A short list from any resource. */
function Latest({ heading, list, params, icon, main, sub, side, to, empty }: {
  heading: string; list: string; params: Record<string, string | number>; icon: LucideIcon; main: (r: Row) => ReactNode; sub?: (r: Row) => ReactNode; side?: (r: Row) => ReactNode; to: string; empty: string;
}) {
  const r = useRows(list, { size: 5, ...params });
  if (!r.allowed) return null;
  return <Panel heading={heading} action={<More to={to} />}>{r.loading ? <None>Loading…</None> : r.items.length ? <Rows>{r.items.map((x) => <Line key={x.id} icon={icon} main={main(x)} sub={sub?.(x)}>{side?.(x)}</Line>)}</Rows> : <None>{r.error?.message ?? empty}</None>}</Panel>;
}
const Leave = () => <Latest heading="Leave requests" list="leave_requests" params={{ status: "pending" }} icon={CalendarDays} to="/m/leave" empty="No leave requests are waiting." main={(r) => r._labels?.staff_id} sub={(r) => `${title(r.kind)}, ${showDay(r.start_date)} to ${showDate(r.end_date)}`} side={(r) => <Status value={r.status} />} />;
const Activity = () => <Latest heading="Recent activity" list="audit_logs" params={{ size: 6 }} icon={ShieldCheck} to="/m/logs" empty="No activity yet." main={(r) => title(r.action)} sub={(r) => `${r.username ?? "Unknown"}, ${showTime(r.created_at)}`} side={(r) => r.entity && <span className="text-sm text-muted-foreground max-sm:hidden">{title(r.entity)}</span>} />;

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

// --- Leadership and office ---
function SuperAdmin() {
  const { school, today } = useMeta();
  const week = dayKey(new Date(new Date(`${today}T00:00`).getTime() - 6 * 864e5));
  const logs = useAllRows("audit_logs", { action: "sign-in", created_at__from: week }), users = useCounts("users", "role", ROLES.map((r) => r[0]));
  const days = Array.from({ length: 7 }, (_, i) => { const d = new Date(); d.setDate(d.getDate() - 6 + i); return d; });
  const roles = ROLES.map((r, i): [string, number] => [r[1], users.counts[i] ?? 0]).filter((r) => r[1]).sort((a, b) => b[1] - a[1]);
  return <Page><Welcome photo about={school ? `You're viewing ${school.name}. Choose All schools above to see the whole platform.` : "Schools, administrators and platform security."} quick={[
    { to: "/m/school_profile?new=1", label: "Add school", icon: School, module: "school_profile", action: "create" }, { to: "/m/users?new=1", label: "Add account", icon: UserPlus, module: "users", action: "create" }, { to: "/m/backup", label: "Back up", icon: ShieldCheck, module: "backup" }]} />
    <Load<Overview> path="/dashboard" rows={2}>{(d) => <OverviewStats d={d} />}</Load>
    <Grid><Trend heading="Sign-ins" about="Last 7 days" x="day" dataKey="count" name="Sign-ins" loading={logs.loading} data={days.map((d) => ({ day: d.toLocaleDateString(locale(), { weekday: "short" }), count: logs.items.filter((l) => dayKey(new Date(l.created_at)) === dayKey(d)).length }))} />
      <Bars heading="Accounts by role" x="role" loading={users.loading} data={roles.map(([role, count]) => ({ role, count }))} series={[{ key: "count", name: "Accounts", color: "var(--chart-1)" }]} />
      <Latest heading="Schools" list="schools" params={{}} icon={Building2} to="/m/school_profile" empty="No schools yet." main={(r) => r.name} sub={(r) => `Code ${r.code}`} side={(r) => <Status value={r.is_active ? "active" : "disabled"} />} /><Activity /></Grid></Page>;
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
const PendingFees = () => { const money = useMoney(); return <Latest heading="Pending fees" list="invoices" params={{ status: "unpaid", sort: "due_date" }} icon={AlertTriangle} to="/m/fees?tab=invoices&status=unpaid" empty="No unpaid invoices." main={(r) => r._labels?.student_id?.replace(/ \(.*/, "")} sub={(r) => `${r.title}, due ${showDay(r.due_date)}`} side={(r) => <b className="font-semibold tabular-nums">{money(r.amount - r.discount - r.paid)}</b>} />; };
const Announcements = () => <Latest heading="Announcements" list="announcements" params={{ size: 4 }} icon={Megaphone} to="/m/events?tab=announcements" empty="No announcements yet." main={(r) => r.title} sub={(r) => <span className="line-clamp-2">{r.body}</span>} />;
/** An empty school can look around the demo to see where this is going. */
function TryDemo() {
  const { enter } = useDemo();
  const students = useRows("students", { size: 1 });
  if (demo.role() || !students.allowed || students.loading || students.total) return null;
  return <Panel><div className="flex flex-wrap items-center gap-4"><FlaskConical className="size-6 text-good" aria-hidden /><p className="min-w-60 flex-1"><b className="block font-semibold">Your school has no students yet</b><span className="text-sm text-muted-foreground">See this dashboard with a fictional school of 2,458 students. Your own records stay as they are.</span></p><Button variant="outline" onClick={() => enter("school_admin")}>Open the demo school</Button></div></Panel>;
}

function SchoolAdmin() {
  return <Page><Welcome photo about="Here is how the school is doing today." quick={[{ to: "/m/students?new=1", label: "Add student", icon: UserPlus, module: "students", action: "create" }, { to: "/m/student_attendance", label: "Take attendance", icon: CalendarCheck, module: "student_attendance", action: "create" }, { to: "/m/fees?tab=invoices&status=unpaid", label: "Record payment", icon: CircleDollarSign, module: "payments", action: "create" }, { to: "/m/notifications?tab=Send", label: "Send message", icon: Send, module: "notifications", action: "create" }]} />
    <TryDemo /><Load<Overview> path="/dashboard">{(d) => <><Headlines d={d} /><Setup />
      <Wide><AttendanceTrend d={d} className="lg:col-span-2" /><StudentSplit /></Wide>
      <Wide><div className="grid content-start gap-5 lg:col-span-2"><MoneyChart /><Admissions /></div><EventsCard /></Wide>
      <Wide><TodaysTimetable /><PendingFees /><Tasks d={d} /></Wide></>}</Load>
    <Grid><Announcements /><Activity /></Grid></Page>;
}
function Principal() {
  return <Page><Welcome photo about="Approvals, attendance and results across the school." quick={[{ to: "/m/examinations?tab=exam_papers&status=submitted", label: "Approve marks", icon: ClipboardCheck, module: "examinations", action: "approve" }, { to: "/m/leave", label: "Leave requests", icon: CalendarDays, module: "leave" }, { to: "/m/notifications?tab=Send", label: "Send message", icon: Send, module: "notifications", action: "create" }]} />
    <Load<Overview> path="/dashboard">{(d) => <><OverviewStats d={d} /><Grid><AttendanceTrend d={d} /><PapersDonut /><Tasks d={d} /><Leave /></Grid></>}</Load>
    <Grid><Latest heading="Applications to review" list="applications" params={{ status: "pending" }} icon={UserPlus} to="/m/admissions" empty="No applications are waiting." main={(r) => r.applicant_name} sub={(r) => `Guardian: ${r.guardian_name}`} side={(r) => <Status value={r.status} />} /><Upcoming /></Grid></Page>;
}
function VicePrincipal() {
  const { today } = useMeta();
  return <Page><Welcome about="Classes, timetables and exams at a glance." quick={[{ to: "/m/timetables", label: "Timetables", icon: CalendarDays, module: "timetables" }, { to: "/m/examinations?tab=exam_papers&new=1", label: "Schedule paper", icon: FileText, module: "examinations", action: "create" }, { to: "/m/student_attendance", label: "Attendance", icon: CalendarCheck, module: "student_attendance", action: "create" }]} />
    <Load<Overview> path="/dashboard">{(d) => <><OverviewStats d={d} /><Grid><AttendanceTrend d={d} /><PapersDonut /></Grid></>}</Load>
    <Grid><Latest heading="Homework due next" list="assignments" params={{ sort: "due_at", due_at__from: today }} icon={ClipboardList} to="/m/homework" empty="No homework is due." main={(r) => r.title} sub={(r) => `${r._labels?.section_id}, due ${showTime(r.due_at)}`} />
      <Latest heading="Exam timetable" list="exam_papers" params={{ sort: "date", date__from: today }} icon={FileText} to="/m/examinations?tab=exam_papers" empty="No exams are scheduled." main={(r) => r.title} sub={(r) => showDate(r.date)} /><Upcoming /></Grid></Page>;
}
function Accountant() {
  const money = useMoney();
  return <Page><Welcome about="Fees, payments and payroll." quick={[{ to: "/m/fees", label: "Record payment", icon: CircleDollarSign, module: "payments", action: "create" }, { to: "/m/ledger?new=1", label: "Add entry", icon: Wallet, module: "ledger", action: "create" }, { to: "/m/accounting", label: "Statement", icon: FileText, module: "accounting" }]} />
    <Load<Overview> path="/dashboard">{(d) => <OverviewStats d={d} />}</Load>
    <Grid><MoneyChart /><InvoiceDonut />
      <Latest heading="Recent payments" list="payments" params={{}} icon={CircleDollarSign} to="/m/payments" empty="No payments yet." main={(r) => r._labels?.student_id ?? r.receipt_no} sub={(r) => `${title(r.method)}${r.paid_at ? `, ${showTime(r.paid_at)}` : ""}`} side={(r) => <b className="tabular-nums">{money(r.amount)}</b>} />
      <Latest heading="Unpaid invoices" list="invoices" params={{ status: "unpaid", sort: "due_date" }} icon={AlertTriangle} to="/m/fees" empty="No unpaid invoices." main={(r) => r._labels?.student_id} sub={(r) => `${r.title}, due ${showDate(r.due_date)}`} side={(r) => <b className="tabular-nums">{money(r.amount - r.discount - r.paid)}</b>} />
      <CountDonut heading="Payslips" center="Payslips" list="payslips" field="status" slices={[["pending", "Waiting for approval", TONE.warn], ["approved", "Ready to pay", TONE.b], ["paid", "Paid", TONE.good], ["rejected", "Rejected", TONE.bad]]} /><Upcoming /></Grid></Page>;
}
function Receptionist() {
  const { today } = useMeta();
  const visitors = useAllRows("visitors", { arrived_at__from: today }), pending = useRows("applications", { size: 1, status: "pending" }), ready = useRows("applications", { size: 1, status: "approved" });
  return <Page><Welcome about="Visitors and admissions at the front desk." quick={[{ to: "/m/visitors?new=1", label: "Sign in visitor", icon: LogIn, module: "visitors", action: "create" }, { to: "/m/admissions?new=1", label: "New application", icon: UserPlus, module: "admissions", action: "create" }]} />
    <Stats loading={visitors.loading} items={[{ label: "Visitors today", value: visitors.total, icon: Users, to: "/m/visitors" }, { label: "In the building", value: visitors.items.filter((v) => !v.departed_at).length, icon: DoorOpen }, { label: "Applications waiting", value: pending.total, icon: FileText, to: "/m/admissions?status=pending" }, { label: "Ready to enroll", value: ready.total, icon: GraduationCap, to: "/m/admissions?status=approved" }]} />
    <Grid><Latest heading="Latest visitors" list="visitors" params={{}} icon={IdCard} to="/m/visitors" empty="No visitors yet." main={(r) => r.name} sub={(r) => `Visiting ${r.host}, ${showTime(r.arrived_at)}`} side={(r) => <Status value={r.departed_at ? "left" : "present"}>{r.departed_at ? "Left" : "Inside"}</Status>} />
      <CountDonut heading="Applications" center="Applications" list="applications" field="status" slices={[["pending", "Waiting for review", TONE.warn], ["approved", "Approved", TONE.b], ["enrolled", "Enrolled", TONE.good], ["rejected", "Rejected", TONE.bad]]} />
      <Latest heading="Recent applications" list="applications" params={{}} icon={UserPlus} to="/m/admissions" empty="No applications yet." main={(r) => r.applicant_name} sub={(r) => r.guardian_phone} side={(r) => <Status value={r.status} />} /><Upcoming /></Grid></Page>;
}
function Librarian() {
  const { today } = useMeta();
  const money = useMoney();
  const books = useAllRows("books"), loans = useAllRows("loans");
  const out = loans.items.filter((l) => !l.returned_on), late = out.filter((l) => l.due_on < today);
  const groups = Object.entries(books.items.reduce<Record<string, number>>((t, b) => ({ ...t, [b.category || "No category"]: (t[b.category || "No category"] ?? 0) + b.copies }), {})).sort((a, b) => b[1] - a[1]);
  const top = groups.slice(0, 6), rest = groups.slice(6).reduce((t, g) => t + g[1], 0);
  return <Page><Welcome about="Loans, returns and the catalog." quick={[{ to: "/m/library?tab=loans&new=1", label: "Lend a book", icon: BookOpen, module: "library", action: "create" }, { to: "/m/library?tab=books&new=1", label: "Add book", icon: LibraryBig, module: "library", action: "create" }]} />
    <Stats loading={loans.loading || books.loading} items={[{ label: "Titles", value: books.total, icon: LibraryBig, to: "/m/library?tab=books" }, { label: "On loan", value: out.length, icon: BookOpen, to: "/m/library?tab=loans" }, { label: "Overdue", value: late.length, icon: AlertTriangle }, { label: "Unpaid fines", value: loans.items.filter((l) => !l.fine_paid).reduce((t, l) => t + l.fine, 0), format: (v) => money(v), icon: Wallet }]} />
    <Grid><Panel heading="Overdue books" action={<More to="/m/library?tab=loans" />}>{late.length ? <Rows>{late.slice(0, 6).map((l) => <Line key={l.id} icon={BookOpen} main={l._labels?.book_id} sub={l._labels?.student_id ?? l._labels?.staff_id}><Status value="overdue">Due {showDay(l.due_on)}</Status></Line>)}</Rows> : <None>No books are overdue.</None>}</Panel>
      <Bars heading="Copies by category" x="category" loading={books.loading} data={[...top, ...(rest ? [["Other", rest] as [string, number]] : [])].map(([category, copies]) => ({ category, copies }))} series={[{ key: "copies", name: "Copies", color: "var(--chart-1)" }]} /><Upcoming /></Grid></Page>;
}
function Transport() {
  const { today } = useMeta();
  const soon = dayKey(new Date(Date.now() + 60 * 864e5));
  const vehicles = useRows("vehicles", { size: 1 }), routes = useRows("routes", { size: 200, sort: "id" }), shown = routes.items.slice(0, 12), riders = useRows("route_students", { size: 1 }), perRoute = useCounts("route_students", "route_id", shown.map((r) => String(r.id))), drivers = useRows("drivers", { size: 200 });
  const expiring = drivers.items.filter((d) => d.license_expires_on && d.license_expires_on <= soon);
  return <Page><Welcome about="Buses, routes and drivers." quick={[{ to: "/m/transport?tab=Live positions", label: "Track buses", icon: Bus, module: "transport" }, { to: "/m/transport?tab=routes&new=1", label: "Add route", icon: RouteIcon, module: "transport", action: "create" }]} />
    <Stats loading={routes.loading} items={[{ label: "Buses", value: vehicles.total, icon: Bus, to: "/m/transport?tab=vehicles" }, { label: "Routes", value: routes.total, icon: RouteIcon, to: "/m/transport?tab=routes" }, { label: "Riders", value: riders.total, icon: Users, to: "/m/transport?tab=route_students" }, { label: "Drivers", value: drivers.total, icon: IdCard, to: "/m/transport?tab=drivers" }]} />
    <Grid><Panel heading="Where buses are now"><LiveBuses /></Panel>
      <Bars heading="Riders by route" x="route" loading={routes.loading || perRoute.loading} data={shown.map((r, i) => ({ route: r.name, riders: perRoute.counts[i] ?? 0 }))} series={[{ key: "riders", name: "Riders", color: "var(--chart-1)" }]} />
      <Panel heading="Licenses to renew">{expiring.length ? <Rows>{expiring.map((d) => <Line key={d.id} icon={IdCard} main={d.name} sub={d.license_no}><Status value={d.license_expires_on < today ? "overdue" : "pending"}>{showDate(d.license_expires_on)}</Status></Line>)}</Rows> : <None>No license expires in the next 60 days.</None>}</Panel><Upcoming /></Grid></Page>;
}
function Warden() {
  const { today } = useMeta();
  const rooms = useAllRows("hostel_rooms"), stays = useAllRows("hostel_allocations"), roll = useRows("hostel_attendance", { size: 200, date: today });
  const now = stays.items.filter((s) => !s.end_date), beds = rooms.items.reduce((t, r) => t + r.beds, 0), taken = (id: number) => now.filter((s) => s.room_id === id).length;
  return <Page><Welcome about="Rooms and residents in your hostel." quick={[{ to: "/m/hostel?tab=Take attendance", label: "Take attendance", icon: CalendarCheck, module: "hostel", action: "create" }, { to: "/m/hostel?tab=hostel_allocations&new=1", label: "Assign room", icon: BedDouble, module: "hostel", action: "create" }]} />
    <Stats loading={rooms.loading || stays.loading} items={[{ label: "Residents", value: now.length, icon: Users, to: "/m/hostel" }, { label: "Beds free", value: Math.max(beds - now.length, 0), icon: BedDouble }, { label: "Beds filled", value: beds ? Math.round((100 * now.length) / beds) : 0, format: (v) => `${Math.round(v)}%`, icon: DoorOpen }, { label: "Marked today", value: roll.total, icon: CalendarCheck, to: "/m/hostel?tab=Take attendance" }]} />
    <Grid><Bars heading="Beds by room" x="room" loading={rooms.loading} data={rooms.items.slice(0, 10).map((r) => ({ room: r.name, taken: taken(r.id), free: Math.max(r.beds - taken(r.id), 0) }))} series={[{ key: "taken", name: "Taken", color: "var(--chart-1)" }, { key: "free", name: "Free", color: "var(--chart-2)" }]} />
      <Panel heading="Residents" action={<More to="/m/hostel" />}>{now.length ? <Rows>{now.slice(0, 6).map((s) => <Line key={s.id} icon={BedDouble} main={s._labels?.student_id} sub={`Since ${showDate(s.start_date)}`}><Status value="room">{s._labels?.room_id}</Status></Line>)}</Rows> : <None>No residents yet.</None>}</Panel><Upcoming /></Grid></Page>;
}

// --- Classroom and family ---
function Teacher() {
  const [paper, setPaper] = useState<Row | null>(null);
  return <Page><Welcome about="Your lessons, classes and marking for today." quick={[{ to: "/m/student_attendance", label: "Take attendance", icon: CalendarCheck, module: "student_attendance", action: "create" }, { to: "/m/homework?tab=assignments&new=1", label: "Set homework", icon: ClipboardList, module: "homework", action: "create" }, { to: "/m/online_learning?new=1", label: "Share lesson", icon: BookOpen, module: "online_learning", action: "create" }]} />
    <Load<any> path="/portal">{(d) => <><Stats items={[{ label: "Lessons today", value: d.today.length, icon: CalendarDays, to: "/m/timetables" }, { label: "Classes to mark", value: d.sections.filter((s: any) => !s.marked).length, icon: CalendarCheck, to: "/m/student_attendance" }, { label: "Mark sheets to fill", value: d.papers.length, icon: FileText }, { label: "Homework to mark", value: d.to_grade.length, icon: ClipboardList, to: "/m/homework?tab=submissions" }]} />
      <Grid>{d.cover?.length > 0 && <Panel heading="Lessons you cover today"><div className="grid gap-2">{d.cover.map((s: Row) => <Slot key={s.id} slot={s} />)}</div></Panel>}<Waiting /><Panel heading={`${d.day}'s lessons`} action={<More to="/m/timetables">Week</More>}>{d.today.length ? <div className="grid gap-2">{d.today.map((s: Row) => <Slot key={s.id} slot={s} />)}</div> : <None>No lessons today.</None>}</Panel>
        <Panel heading="Your classes">{d.sections.length ? <Rows>{d.sections.map((s: any) => <Line key={s.id} icon={Users} main={s.name}><Status value={s.marked ? "present" : "pending"}>{s.marked ? "Attendance taken" : "Not taken yet"}</Status></Line>)}</Rows> : <None>No classes are assigned to you yet. Ask the school office to add you under Subjects.</None>}</Panel>
        <Panel heading="Marks to enter">{d.papers.length ? <Rows>{d.papers.map((p: Row) => <Line key={p.id} icon={FileText} main={p.title} sub={title(p.status)}><Button size="sm" onClick={() => setPaper(p)}>Enter marks</Button></Line>)}</Rows> : <None>All marks are in.</None>}</Panel>
        <Panel heading="Homework to mark" action={<More to="/m/homework?tab=submissions" />}>{d.to_grade.length ? <Rows>{d.to_grade.slice(0, 6).map((s: Row) => <Line key={s.id} icon={ClipboardList} main={s._labels?.assignment_id} sub={s._labels?.student_id} />)}</Rows> : <None>Nothing to mark.</None>}</Panel><Upcoming /></Grid></>}</Load>
    {paper && <Modal wide heading={paper.title} onClose={() => setPaper(null)}><MarkSheet paperId={paper.id} /></Modal>}</Page>;
}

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
function Family() {
  const { user } = useMeta();
  const [at, setAt] = useState("0");
  const student = user.role === "student";
  return <Page><Welcome about={student ? "Your lessons, homework and results." : "How your children are doing at school."} quick={[{ to: "/m/homework", label: "Homework", icon: ClipboardList, module: "homework" }, { to: "/m/results", label: "Results", icon: BookOpenCheck, module: "results" }, { to: "/m/fees", label: "Fees", icon: Wallet, module: "fees" },
    { to: "/m/student_leave?new=1", label: "Ask for leave", icon: CalendarDays, module: "student_leave", action: "create" }, { to: "/m/certificates", label: "Digital ID", icon: IdCard, module: "certificates" }]} />
    <Load<any> path="/portal">{(d) => !d.children.length ? <Empty icon={GraduationCap}>No student record is linked to this account yet. Ask the school office to link it.</Empty> : <>
      {d.children.length > 1 && <Tabs value={at} onValueChange={setAt}><TabsList>{d.children.map((c: any, i: number) => <TabsTrigger key={c.id} value={String(i)}>{c.student.name}</TabsTrigger>)}</TabsList></Tabs>}
      <ChildPage key={at} c={d.children[Number(at)] ?? d.children[0]} day={d.day} /></>}</Load></Page>;
}

const BY_ROLE: Record<string, ComponentType> = {
  super_admin: SuperAdmin, school_admin: SchoolAdmin, principal: Principal, vice_principal: VicePrincipal, accountant: Accountant, teacher: Teacher, receptionist: Receptionist,
  librarian: Librarian, transport_manager: Transport, hostel_warden: Warden, parent: Family, student: Family,
};
export default function Dashboard() {
  const { user, school } = useMeta();
  const View = BY_ROLE[user.role];
  return <View key={school?.id} />;
}
