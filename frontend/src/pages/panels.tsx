/** Screens for work that isn't a plain list: roll call, marks, timetables, statements, messages and security. */
import { useQueryClient } from "@tanstack/react-query";
import { BadgeCheck, Bus, CheckCheck, Download, GraduationCap, LockKeyhole, Mail, MapPin, Printer, Send, Upload, UserCheck, UsersRound, Wallet, TrendingDown, TrendingUp } from "lucide-react";
import { useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { api, query, type Row } from "@/api";
import { Choice, DatePicker, Picker, SmartForm } from "@/app/form";
import { Act, Avatar, Empty, Grid, Hint, Load, Modal, None, Panel, Records, Rows, Line, Stats, Status, type Column } from "@/app/kit";
import { Button } from "@/components/ui/button";
import { Checkbox } from "@/components/ui/checkbox";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { t } from "@/i18n";
import { showTime, title, useCan, useMeta, useMoney, useRun } from "@/lib/core";
import { cn } from "@/lib/utils";
import { CLASSROOM, CoverLessons, NeedsHelp, type PanelInfo } from "./classroom";

const Bar = ({ children }: { children: React.ReactNode }) => <div className="no-print mb-5 flex flex-wrap items-end gap-3">{children}</div>;
const Pick = ({ label, children }: { label: string; children: React.ReactNode }) => <div className="grid w-full gap-1.5 sm:w-64"><Label>{label}</Label>{children}</div>;

// --- Attendance ---
const MARKS: Record<string, string[]> = { student: ["present", "absent", "late", "excused"], hostel: ["present", "absent", "late", "excused"], staff: ["present", "absent", "late", "leave"] };
const TINT: Record<string, string> = { present: "border-emerald-500/60 bg-emerald-500/12 text-good", absent: "border-red-500/60 bg-red-500/12 text-bad" };
type Person = { id: number; name: string; number: string; status: string | null; note: string | null; on_leave?: boolean };

function RollSheet({ kind, date, filter, people }: { kind: string; date: string; filter: Record<string, number | null>; people: Person[] }) {
  const run = useRun();
  const [marks, setMarks] = useState<Record<number, string>>(() => Object.fromEntries(people.map((p) => [p.id, p.status ?? (p.on_leave ? "excused" : "present")])));
  if (!people.length) return <Empty icon={UsersRound}>Nobody to mark here.</Empty>;
  const count = (m: string) => people.filter((p) => marks[p.id] === m).length;
  return <>
    <div className="mb-4 flex flex-wrap gap-2">{MARKS[kind].map((m) => <Status key={m} value={m}>{title(m)} {count(m)}</Status>)}</div>
    <Records rows={people} keyOf={(p) => p.id} columns={[
      { label: "Name", cell: (p) => <span className="flex items-center gap-3 font-medium max-md:justify-end"><Avatar name={p.name} className="size-8" />{p.name}{p.on_leave && <Status value="leave">On approved leave</Status>}</span> }, { label: "Number", cell: (p) => p.number },
      { label: "Attendance", cell: (p) => <div className="flex flex-wrap justify-end gap-1.5 md:justify-start" role="radiogroup" aria-label={`Attendance for ${p.name}`}>
        {MARKS[kind].map((m) => <label key={m} className={cn("cursor-pointer rounded-full border px-3 py-1 text-sm transition-colors has-focus-visible:ring-3 has-focus-visible:ring-ring/50", marks[p.id] === m ? cn("font-semibold", TINT[m] ?? "border-amber-500/60 bg-amber-500/15 text-warn") : "text-muted-foreground hover:bg-muted")}>
          <input type="radio" className="sr-only" name={`p${p.id}`} checked={marks[p.id] === m} onChange={() => setMarks({ ...marks, [p.id]: m })} />{title(m)}</label>)}</div> }]} />
    <div className="border bg-card sticky bottom-3 z-10 mt-4 flex flex-wrap items-center justify-between gap-3 rounded-2xl p-3 pl-5 shadow-lg">
      <span className="text-sm text-muted-foreground">{people.every((p) => p.status) ? "Already marked. Saving updates it." : "Not marked yet. Everyone starts as present."}</span>
      <Act onClick={() => run(() => api.put(`/attendance/${kind}`, { date, ...filter, entries: people.map((p) => ({ id: p.id, status: marks[p.id], note: p.note })) }), "Attendance saved")}>Save attendance</Act></div>
  </>;
}

const rollCall = (kind: "student" | "staff" | "hostel") => function Roll() {
  const { today } = useMeta();
  const [date, setDate] = useState(today);
  const [group, setGroup] = useState<number | null>(null);
  const key = kind === "student" ? "section_id" : "hostel_id";
  const filter = kind === "staff" ? {} : { [key]: group };
  const path = `/attendance/${kind}${query({ date, ...filter })}`;
  return <>
    <Bar><Pick label="Date"><DatePicker label="Date" value={date} max={today} onChange={(d) => d && setDate(d)} /></Pick>
      {kind !== "staff" && <Pick label={kind === "student" ? "Section" : "Hostel"}><Picker list={kind === "student" ? "sections" : "hostels"} value={group} onChange={setGroup} /></Pick>}</Bar>
    {kind === "student" && !group ? <Empty icon={UserCheck}>Choose a section to take attendance.</Empty>
      : <Load<Person[]> key={path} path={path}>{(people) => <RollSheet key={JSON.stringify(people)} kind={kind} date={date} filter={filter} people={people} />}</Load>}
  </>;
};

// --- Marks ---
type Sheet = { paper: Row; students: (Person & { marks: number | null; absent: boolean; remark: string | null })[] };
export const MarkSheet = ({ paperId }: { paperId: number }) => <Load<Sheet> path={`/papers/${paperId}/marks`}>{(s) => <MarkRows key={s.paper.status} sheet={s} />}</Load>;

function MarkRows({ sheet: { paper, students } }: { sheet: Sheet }) {
  const run = useRun(), can = useCan();
  const [rows, setRows] = useState(students);
  const open = can("results", "edit") && ["draft", "rejected"].includes(paper.status);
  const set = (id: number, change: Partial<Sheet["students"][0]>) => setRows(rows.map((r) => (r.id === id ? { ...r, ...change } : r)));
  const save = (submit: boolean) => run(() => api.put(`/papers/${paper.id}/marks`, { submit, entries: rows.map(({ id, marks, absent, remark }) => ({ id, marks, absent, remark })) }), submit ? "Sent for approval" : "Marks saved");
  return <div>
    <p className="mb-4 flex items-center gap-3 text-sm text-muted-foreground"><Status value={paper.status} />Maximum {paper.max_marks}, pass {paper.pass_marks}</p>
    <Records rows={rows} keyOf={(r) => r.id} columns={[
      { label: "Student", cell: (r) => <span className="font-semibold">{r.name}</span> },
      { label: "Marks", cell: (r) => <Input type="number" className="w-24" min={0} max={paper.max_marks} step={0.5} aria-label={`Marks for ${r.name}`} disabled={!open || r.absent} value={r.absent ? "" : r.marks ?? ""} onChange={(e) => set(r.id, { marks: e.target.value === "" ? null : Number(e.target.value) })} /> },
      { label: "Absent", cell: (r) => <Checkbox aria-label={`${r.name} was absent`} disabled={!open} checked={r.absent} onCheckedChange={(v) => set(r.id, { absent: !!v })} /> },
      { label: "Remark", cell: (r) => <Input aria-label={`Remark for ${r.name}`} disabled={!open} maxLength={200} value={r.remark ?? ""} onChange={(e) => set(r.id, { remark: e.target.value || null })} /> }]} />
    {open && <footer className="mt-4 flex justify-end gap-2"><Act variant="outline" onClick={() => save(false)}>Save draft</Act><Act onClick={() => save(true)}>Submit for approval</Act></footer>}
  </div>;
}

// --- Timetable ---
const DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"];
const HUES = ["border-l-chart-1", "border-l-chart-2", "border-l-chart-3", "border-l-chart-4"];
export const Slot = ({ slot: s }: { slot: Row }) => (
  <div className={cn("rounded-xl border border-l-4 bg-card p-3", HUES[s.subject_id % 4])}><div className="flex flex-wrap justify-between gap-x-3"><b>{s._labels?.subject_id}</b><span className="text-sm tabular-nums text-muted-foreground">{s.start_time.slice(0, 5)}–{s.end_time.slice(0, 5)}</span></div>
    <p className="text-sm text-muted-foreground">{[s._labels?.section_id, s._labels?.room_id].filter(Boolean).join(", ")}</p></div>);
function Week() {
  const { user, today } = useMeta();
  const mine = ["teacher", "student", "parent"].includes(user.role);
  const [section, setSection] = useState<number | null>(null);
  const now = new Date(`${today}T00:00:00Z`).toLocaleDateString("en-GB", { weekday: "long", timeZone: "UTC" });
  return <>
    {!mine && <Bar><Pick label="Section"><Picker list="sections" value={section} onChange={setSection} /></Pick></Bar>}
    {!mine && !section ? <Empty>Choose a section to see its week.</Empty> : (
      <Load<{ items: Row[] }> path={`/r/timetable_slots${query({ section_id: section, size: 200, sort: "start_time" })}`}>{({ items }) => (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 2xl:grid-cols-6">{DAYS.filter((d) => d !== "Sunday" || items.some((i) => i.weekday === d)).map((d) => (
          <section key={d} className={cn("rounded-2xl p-3", d === now ? "bg-secondary" : "bg-muted/60")}><h3 className="mb-3 flex justify-between font-semibold">{d}{d === now && <span className="text-sm font-medium text-secondary-foreground">Today</span>}</h3>
            <div className="grid gap-2">{items.filter((i) => i.weekday === d).map((i) => <Slot key={i.id} slot={i} />)}{!items.some((i) => i.weekday === d) && <None>No lessons</None>}</div></section>))}</div>)}</Load>)}
  </>;
}

// --- Students ---
function MoveStudents() {
  const run = useRun(), can = useCan();
  const [from, setFrom] = useState<number | null>(null);
  const [picked, setPicked] = useState<Set<number>>(new Set());
  if (!can("promotion", "create")) return <Empty>Your role can view movements but not move students.</Empty>;
  return <>
    <Bar><Pick label="From section"><Picker list="sections" value={from} onChange={(id) => { setFrom(id); setPicked(new Set()); }} /></Pick></Bar>
    {!from ? <Empty icon={GraduationCap}>Choose the section students are leaving.</Empty> : (
      <Load<{ items: Row[] }> path={`/r/students${query({ section_id: from, status: "active", size: 200 })}`}>{({ items }) => !items.length ? <Empty>This section has no active students.</Empty> : (
        <Grid>
          <Panel heading="Students" action={<Label className="flex items-center gap-2"><Checkbox checked={picked.size === items.length} onCheckedChange={(v) => setPicked(new Set(v ? items.map((i) => i.id) : []))} />Select all</Label>}>
            <div className="grid gap-1">{items.map((i) => <Label key={i.id} className="flex items-center gap-3 rounded-lg p-2 font-normal hover:bg-muted"><Checkbox checked={picked.has(i.id)} onCheckedChange={() => { const n = new Set(picked); if (!n.delete(i.id)) n.add(i.id); setPicked(n); }} />{i.full_name}<span className="ml-auto text-muted-foreground">{i.admission_no}</span></Label>)}</div></Panel>
          <Panel heading={`${picked.size} selected`}><SmartForm submit="Move students" fields={[
            { name: "kind", label: "Reason", type: "choice", choices: ["promotion", "section change", "transfer", "withdrawal", "graduation"], required: true, default: "promotion" },
            { name: "to_section_id", label: "New section", type: "ref", ref: "sections", help: "Not needed when students are leaving the school" }, { name: "note", label: "Note", type: "string" }]}
            onSubmit={async (v) => { if (await run(() => api.post("/students/move", { ...v, student_ids: [...picked] }), (r) => `${r.moved} students moved`)) setPicked(new Set()); }} /></Panel>
        </Grid>)}</Load>)}
  </>;
}

function ReportCards() {
  const go = useNavigate();
  const { user } = useMeta();
  const [q, setQ] = useState("");
  const table = (rows: { id: number; name: string; number: string; section?: string }[]) => !rows.length ? <Empty>No students to show.</Empty> : (
    <Records rows={rows} keyOf={(r) => r.id} columns={[{ label: "Student", cell: (r) => <span className="font-semibold">{r.name}</span> }, { label: "Admission number", cell: (r) => r.number }, { label: "Section", cell: (r) => r.section ?? "–" },
      { label: "Actions", actions: true, cell: (r) => <div className="flex justify-end gap-2"><Button size="sm" variant="outline" onClick={() => go(`/progress/${r.id}`)}>Progress</Button><Button size="sm" variant="outline" onClick={() => go(`/report/${r.id}`)}>Report card</Button></div> }]} />);
  if (user.role === "parent" || user.role === "student") return <Load<any> path="/portal">{({ children }) => table(children.map((c: any) => ({ id: c.id, name: c.student.name, number: c.student.number, section: c.student.section })))}</Load>;
  return <><Bar><Pick label="Find a student"><Input className="bg-card" type="search" aria-label="Find a student" placeholder="Name or admission number" value={q} onChange={(e) => setQ(e.target.value)} /></Pick></Bar>
    <Load<{ items: Row[] }> path={`/r/students${query({ q, status: "active", size: 50 })}`}>{({ items }) => table(items.map((s) => ({ id: s.id, name: s.full_name, number: s.admission_no, section: s._labels?.section_id })))}</Load></>;
}

// --- Money ---
function RunPayroll() {
  const run = useRun();
  const { today } = useMeta();
  return <Panel className="max-w-xl" heading="Create payslips"><Hint>Makes a payslip for each staff member with a salary, less any approved unpaid leave. Payslips then wait for approval.</Hint>
    <SmartForm submit="Create payslips" fields={[{ name: "month", label: "Month", type: "string", required: true, default: today.slice(0, 7), help: "Year and month, for example 2026-04" }]}
      onSubmit={(v) => run(() => api.post("/payroll/run", v), (r) => r.created ? `${r.created} payslips created` : "Everyone already has a payslip for this month")} /></Panel>;
}

type Entry = { category: string; amount: number };
export type StatementData = { income: Entry[]; expense: Entry[]; total_income: number; total_expense: number; net: number; unreconciled_payments: Row[]; unreconciled_entries: number };
function Statement() {
  const { today } = useMeta();
  const money = useMoney(), run = useRun(), can = useCan();
  const [start, setStart] = useState(`${today.slice(0, 8)}01`);
  const [end, setEnd] = useState(today);
  const side = (heading: string, lines: Entry[], total: number) => <Panel heading={heading}><dl className="divide-y">{lines.map((l) => <div key={l.category} className="flex justify-between gap-4 py-2.5"><dt>{l.category}</dt><dd className="tabular-nums">{money(l.amount)}</dd></div>)}
    <div className="flex justify-between py-2.5 font-bold"><dt>Total</dt><dd className="tabular-nums">{money(total)}</dd></div></dl></Panel>;
  return <>
    <Bar><Pick label="From"><DatePicker label="From" value={start} onChange={(d) => d && setStart(d)} /></Pick>
      <Pick label="To"><DatePicker label="To" value={end} onChange={(d) => d && setEnd(d)} /></Pick><Button variant="outline" className="ml-auto" onClick={() => print()}><Printer />Print</Button></Bar>
    <Load<StatementData> path={`/accounting/statement${query({ start, end })}`}>{(d) => <div className="grid gap-5">
      <Stats items={[{ label: "Income", value: d.total_income, format: money, icon: TrendingUp }, { label: "Expenses", value: d.total_expense, format: money, icon: TrendingDown }, { label: "Net for the period", value: d.net, format: money, icon: Wallet }]} />
      <Grid>{side("Income", d.income, d.total_income)}{side("Expenses", d.expense, d.total_expense)}</Grid>
      <Panel heading="Payments to reconcile">
        {d.unreconciled_entries > 0 && <Hint>{d.unreconciled_entries} income and expense entries also need matching. Edit them under Income and expenses.</Hint>}
        {d.unreconciled_payments.length ? <Records rows={d.unreconciled_payments} keyOf={(p) => p.id} columns={[{ label: "Receipt", cell: (p) => p.receipt_no }, { label: "Student", cell: (p) => p._labels?.student_id }, { label: "Method", cell: (p) => title(p.method) }, { label: "Amount", num: true, cell: (p) => money(p.amount) },
          { label: "Actions", actions: true, cell: (p) => can("accounting", "edit") && <Act size="sm" variant="outline" onClick={() => run(() => api.post(`/payments/${p.id}/reconcile`), "Matched")}>Mark as matched</Act> }]} /> : <None>Every payment in this period is matched.</None>}</Panel></div>}</Load>
  </>;
}

declare global { interface Window { Razorpay?: new (o: object) => { open: () => void } } }
export async function payOnline(invoiceId: number) {
  const order = await api.post(`/invoices/${invoiceId}/checkout`);
  if (!window.Razorpay) await new Promise<void>((ok, no) => {
    document.head.append(Object.assign(document.createElement("script"), { src: "https://checkout.razorpay.com/v1/checkout.js", onload: () => ok(), onerror: () => no(new Error("The payment page couldn't load.")) }));
  });
  return new Promise((ok, no) => new window.Razorpay!({
    key: order.key, amount: order.amount, currency: order.currency, name: order.name, description: order.description, order_id: order.order_id,
    handler: (r: Record<string, string>) => api.post(`/payments/${order.payment_id}/confirm`, { razorpay_payment_id: r.razorpay_payment_id, razorpay_signature: r.razorpay_signature }).then(ok, no),
    modal: { ondismiss: () => no(new Error("Payment not completed. If money left your account, use Check payment under Payments.")) },
  }).open());
}

function Branches() {
  const money = useMoney();
  return <Load<any[]> path="/branches/compare">{(rows) => !rows.length ? <Empty>Add a branch to compare campuses.</Empty> : <Records rows={rows} keyOf={(r) => r.branch} columns={[
    { label: "Branch", cell: (r) => <span className="font-semibold">{r.branch}</span> }, { label: "Students", num: true, cell: (r) => r.students }, { label: "Staff", num: true, cell: (r) => r.staff },
    { label: "Attendance, 30 days", num: true, cell: (r) => r.attendance === null ? "–" : `${r.attendance}%` }, { label: "Fees outstanding", num: true, cell: (r) => r.outstanding === null ? "–" : money(r.outstanding) }]} />}</Load>;
}

export function LiveBuses() {
  return <Load<Row[]> path="/transport/live">{(rows) => !rows.length ? <Empty icon={Bus}>No bus has reported its position yet. Trackers send it to the GPS address in the README.</Empty> : (
    <Rows>{rows.map((r) => <Line key={r.id} icon={Bus} main={r._labels?.vehicle_id} sub={`${showTime(r.recorded_at)}${r.speed_kmh === null ? "" : `, ${r.speed_kmh} km/h`}`}>
      <Button size="sm" variant="outline" asChild><a href={`https://www.openstreetmap.org/?mlat=${r.latitude}&mlon=${r.longitude}#map=16/${r.latitude}/${r.longitude}`} target="_blank" rel="noreferrer"><MapPin />Map</a></Button></Line>)}</Rows>)}</Load>;
}

// --- Notifications ---
export type Message = { id: number; title: string; body: string; at: string; read: boolean };
export function useMarkRead() {
  const client = useQueryClient();
  return async () => { await api.post("/inbox/read"); await client.invalidateQueries(); };
}
function InboxPage() {
  const mark = useMarkRead();
  return <Load<Message[]> path="/inbox">{(items) => !items.length ? <Empty icon={Mail}>No messages.</Empty> : <>
    {items.some((i) => !i.read) && <Bar><Act variant="outline" onClick={mark}><CheckCheck />Mark all as read</Act></Bar>}
    <div className="grid max-w-3xl gap-3">{items.map((i) => <article key={i.id} className={cn("soft rounded-2xl border bg-card p-5", !i.read && "border-primary/50")}><div className="flex justify-between gap-4"><h3 className="font-semibold" translate="no">{i.title}</h3>{!i.read && <Status value="new">New</Status>}</div>
      <p className="my-2 whitespace-pre-wrap" translate="no">{i.body}</p><p className="text-sm text-muted-foreground">{showTime(i.at)}</p></article>)}</div></>}</Load>;
}
function SendMessage() {
  const run = useRun();
  const { channels } = useMeta();
  const [n, setN] = useState(0);
  const off = Object.keys(channels).filter((c) => !channels[c]);
  return <Panel className="max-w-2xl" heading={<span className="flex items-center gap-2"><Send className="size-4" />Send a message</span>}>
    {off.length > 0 && <Hint>Not set up on this server: {off.map(title).join(", ")}.</Hint>}
    <SmartForm key={n} submit="Send message" steps={[{ name: "", fields: [
      { name: "channel", label: "Send by", type: "choice", choices: Object.keys(channels).filter((c) => channels[c]), required: true, default: "in_app" },
      { name: "audience", label: "To", type: "choice", choices: ["everyone", "staff", "teachers", "parents", "students"], required: true, default: "everyone" },
      { name: "section_id", label: "Only this section", type: "ref", ref: "sections" }, { name: "title", label: "Title", type: "string", required: true }, { name: "body", label: "Message", type: "text", required: true }] }]}
      onSubmit={async (v) => { if (await run(() => api.post("/notifications/send", v), (r) => `Sent to ${r.people} people`)) setN(n + 1); }} /></Panel>;
}

// --- Security ---
function Permissions() {
  type Data = { actions: Record<string, string>; modules: { key: string; title: string; area: string }[]; grid: Record<string, Record<string, string>> };
  const run = useRun(), can = useCan();
  const { user, school } = useMeta();
  const [role, setRole] = useState("teacher");
  if (!school) return <Empty>Choose a school at the top of the page to see its permissions.</Empty>;
  const open = can("rbac", "manage permissions") && role !== user.role && (role !== "school_admin" || user.role === "super_admin");
  return <Load<Data> path="/permissions">{(d) => <>
    <Bar><Pick label="Role"><Choice label="Role" value={role} onChange={setRole} options={Object.keys(d.grid)} /></Pick>{!open && <span className="pb-2 text-sm text-muted-foreground">You can view this role but not change it.</span>}</Bar>
    <Hint>These set what a role can do. Teachers, parents, students and wardens still see only the people assigned to them.</Hint>
    <div className="soft overflow-x-auto rounded-2xl border bg-card"><Table><TableHeader className="bg-muted/70"><TableRow><TableHead className="px-4">Module</TableHead>{Object.values(d.actions).map((a) => <TableHead key={a} className="text-center">{title(a)}</TableHead>)}</TableRow></TableHeader>
      <TableBody>{d.modules.map((m) => <TableRow key={m.key}><TableHead scope="row" className="sticky left-0 bg-card px-4 max-sm:whitespace-normal">{m.title}</TableHead>{Object.entries(d.actions).map(([k, a]) => {
        const has = d.grid[role][m.key].includes(k);
        return <TableCell key={k} className="text-center"><Checkbox checked={has} disabled={!open} aria-label={`${title(role)}: ${a} ${m.title}`} onCheckedChange={() => run(() => api.put("/permissions", { role, module: m.key, actions: has ? d.grid[role][m.key].replace(k, "") : d.grid[role][m.key] + k }), "Permission saved")} /></TableCell>;
      })}</TableRow>)}</TableBody></Table></div></>}</Load>;
}

function Registrations() {
  const run = useRun(), can = useCan();
  const { user } = useMeta();
  const [open, setOpen] = useState<Row | null>(null);
  const columns: Column<Row>[] = [{ label: "Name", cell: (r) => <span className="font-semibold">{r.full_name}</span> }, { label: "Username", cell: (r) => r.username }, { label: "Asked to join as", cell: (r) => title(r.role) }, { label: "Child", cell: (r) => r.child ? <span translate="no">{r.child.label}</span> : "–" }, { label: "Contact", cell: (r) => [r.email, r.phone].filter(Boolean).join(", ") || "–" },
    { label: "Actions", actions: true, cell: (r) => <div className="flex justify-end gap-2">{can("registration", "approve") && <Button size="sm" onClick={() => setOpen(r)}>Review</Button>}
      {can("registration", "reject") && <Act size="sm" variant="outline" onClick={() => run(() => api.post(`/registrations/${r.id}/reject`, { role: r.role }), "Registration rejected")}>Reject</Act>}</div> }];
  return <Load<Row[]> path="/registrations">{(rows) => <>
    {rows.length ? <Records rows={rows} columns={columns} keyOf={(r) => r.id} /> : <Empty icon={BadgeCheck}>No accounts are waiting for activation.</Empty>}
    {open && <Modal heading={t(`Activate ${open.full_name}`)} about="Check this person's identity first. Linking a record decides what they can see." onClose={() => setOpen(null)}>
      <SmartForm submit="Activate account" fields={[
        { name: "role", label: "Role", type: "choice", required: true, default: open.role, choices: ["principal", "vice_principal", "accountant", "teacher", "receptionist", "librarian", "transport_manager", "hostel_warden", "parent", "student", ...(user.role === "super_admin" ? ["school_admin"] : [])] },
        ...(["parent", "student"].includes(open.role) ? [{ name: "student_id", label: open.role === "parent" ? "Child" : "Student record", type: "ref" as const, ref: "students", default: open.child?.id, defaultLabel: open.child?.label, help: open.child ? "They gave this child's grade and student ID" : null, source: `/users/${open.id}/records` }] : [{ name: "staff_id", label: "Staff record", type: "ref" as const, ref: "staff", source: `/users/${open.id}/records` }])]}
        onSubmit={async (v) => { if (await run(() => api.post(`/registrations/${open.id}/approve`, v), "Account activated")) setOpen(null); }} /></Modal>}</>}</Load>;
}

function LockedAccounts() {
  const run = useRun(), can = useCan();
  return <><Hint>After 3 failed attempts an account pauses for 30 seconds. After 5 it locks for 15 minutes.</Hint>
    <Load<any[]> path="/locked-accounts">{(rows) => !rows.length ? <Empty icon={LockKeyhole}>No recent failed sign-ins.</Empty> : <Records rows={rows} keyOf={(r) => r.id} columns={[
      { label: "Name", cell: (r) => <span className="font-semibold">{r.name}</span> }, { label: "Username", cell: (r) => r.username }, { label: "Failed attempts", num: true, cell: (r) => r.failed_attempts },
      { label: "Locked until", cell: (r) => r.locked_until ? <Status value="locked">{showTime(r.locked_until)}</Status> : "Not locked" },
      { label: "Actions", actions: true, cell: (r) => can("login_protection", "edit") && <Act size="sm" variant="outline" onClick={() => run(() => api.post(`/users/${r.id}/unlock`), "Account unlocked")}>Unlock</Act> }]} />}</Load></>;
}

function Backups() {
  const run = useRun();
  const file = useRef<HTMLInputElement>(null);
  const [result, setResult] = useState<any>(null);
  return <Grid>
    <Panel heading="Create a backup"><Hint>Downloads one encrypted file with every school's records. Only this server's key can open it, so keep a copy of that key too.</Hint>
      <Act onClick={() => run(() => api.save("POST", "/backup", "edusphere.campusly-backup"), "Backup downloaded")}><Download />Download backup</Act></Panel>
    <Panel heading="Test a backup"><Hint>Restores the file into a temporary area, counts the records, then removes them. Live data isn't touched.</Hint>
      <input ref={file} type="file" hidden aria-label="Backup file" onChange={(e) => { const f = e.target.files?.[0]; e.target.value = ""; setResult(null); if (f) run(async () => setResult(await api.upload("/backup/verify", f)), "The backup restores correctly"); }} />
      <Button variant="outline" onClick={() => file.current?.click()}><Upload />Choose backup file</Button>
      {result && <p className="mt-4 text-sm">Made {showTime(result.created_at)}. {result.rows} records in {Object.keys(result.tables).length} tables restored.</p>}</Panel></Grid>;
}

/** Extra tabs by module. `needs` is the action required to see the tab; `first` puts it before the lists. */
export const PANELS: Record<string, PanelInfo[]> = {
  ...CLASSROOM,
  branches: [{ name: "Compare", view: Branches }],
  registration: [{ name: "Waiting for activation", view: Registrations }],
  student_attendance: [{ name: "Take attendance", view: rollCall("student"), needs: "create", first: true }],
  staff_attendance: [{ name: "Take attendance", view: rollCall("staff"), needs: "create", first: true }],
  hostel: [{ name: "Take attendance", view: rollCall("hostel"), needs: "create" }],
  promotion: [{ name: "Move students", view: MoveStudents, first: true }],
  timetables: [{ name: "Week", view: Week, first: true }, { name: "Cover", view: CoverLessons, needs: "edit" }],
  results: [{ name: "Report cards", view: ReportCards, first: true }, { name: "Need help", view: NeedsHelp, not: ["parent", "student"] }],
  payroll: [{ name: "Create payslips", view: RunPayroll, needs: "create" }],
  accounting: [{ name: "Statement", view: Statement }],
  transport: [{ name: "Live positions", view: () => <Panel heading="Latest bus positions"><LiveBuses /></Panel> }],
  notifications: [{ name: "Inbox", view: InboxPage, first: true }, { name: "Send", view: SendMessage, needs: "create" }],
  rbac: [{ name: "Permissions", view: Permissions }],
  login_protection: [{ name: "Failed sign-ins", view: LockedAccounts }],
  backup: [{ name: "Backups", view: Backups }],
};
