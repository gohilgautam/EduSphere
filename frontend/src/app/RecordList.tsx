import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { ArrowDown, ArrowUp, ChevronLeft, ChevronRight, ChevronsUpDown, Columns3, Download, Eye, MoreHorizontal, Pencil, Plus, Search, SlidersHorizontal, Trash2, Upload, X } from "lucide-react";
import { useDeferredValue, useRef, useState, type ReactNode } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { api, query, type Field, type List, type Module, type Row } from "@/api";
import { Button } from "@/components/ui/button";
import { DropdownMenu, DropdownMenuCheckboxItem, DropdownMenuContent, DropdownMenuItem, DropdownMenuSeparator, DropdownMenuTrigger } from "@/components/ui/dropdown-menu";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Popover, PopoverContent, PopoverTrigger } from "@/components/ui/popover";
import { locale, t } from "@/i18n";
import { labelOf, title, useMeta, useRows, useRun, useYear } from "@/lib/core";
import { ICONS } from "@/lib/catalog";
import { cn } from "@/lib/utils";
import { Choice, DatePicker, Picker, singular, SmartForm, useEditable, type FormField } from "./form";
import { Act, Avatar, Empty, Facts, Hint, Loading, Modal, Records, Value, type Column } from "./kit";
import { ChooseQuestions, FormReplies, QuizScores } from "@/pages/classroom";
import { MarkSheet, payOnline } from "@/pages/panels";

type Ask = { heading: string; submit: string; fields: FormField[]; send: (v: any) => Promise<unknown>; done: string | ((r: any) => string) };
type StepButton = { label: string; act: () => unknown };

const PAY: FormField[] = [
  { name: "amount", label: "Amount", type: "decimal", required: true },
  { name: "method", label: "Method", type: "choice", choices: ["cash", "cheque", "bank transfer", "upi", "card"], required: true, default: "cash" },
  { name: "reference", label: "Reference", type: "string" },
];

/** Workflow steps that apply to one record. */
function useSteps(module: Module, ask: (a: Ask) => void, show: (heading: string, body: ReactNode) => void, close: () => void) {
  const { user, online_payments, modules } = useMeta();
  const run = useRun();
  const go = useNavigate();
  const can = (action: string, key = module.key) => !!modules.find((m) => m.key === key)?.actions.includes(action);
  const family = user.role === "student" || user.role === "parent";
  const post = (label: string, path: string, done: string | ((r: any) => string), body?: unknown): StepButton => ({ label, act: () => run(() => api.post(path, body), done) });

  return (list: List, r: Row): StepButton[] => {
    const steps: StepButton[] = [];
    const add = (when: unknown, step: StepButton) => { if (when) steps.push(step); };
    switch (list.key) {
      case "users":
        if (!can("edit") || r.id === user.id || (user.role !== "super_admin" && ["super_admin", "school_admin"].includes(r.role))) break;
        add(true, { label: "Set password", act: () => ask({ heading: `Set a password for ${r.full_name}`, submit: "Set password",
          done: `Password changed. Give it to ${r.full_name} privately.`, send: (v) => api.put(`/users/${r.id}/password`, v),
          fields: [{ name: "password", label: "New password", type: "password", required: true, min: 10, help: "At least 10 characters. They are signed out on every device." }] }) });
        add(r.status === "active", { label: "Create password link", act: () => run(async () => {
          const { link } = await api.post<{ link: string }>(`/users/${r.id}/reset-link`);
          show("Password link", <div className="grid gap-4"><p>Send this to {r.full_name}. It works once and expires in 24 hours.</p>
            <Input readOnly value={link} aria-label="Link" onFocus={(e) => e.target.select()} />
            <Act className="justify-self-end" onClick={() => run(() => navigator.clipboard.writeText(link), "Link copied")}>Copy link</Act></div>);
        }) });
        add(r.role !== "super_admin", { label: r.role === "parent" ? "Link child" : "Link record", act: () => ask({ heading: t(`Link ${r.full_name}`), submit: "Link", done: "Account linked",
          fields: [{ name: "record_id", label: r.role === "parent" ? "Child" : r.role === "student" ? "Student record" : "Staff record", type: "ref", ref: "records", source: `/users/${r.id}/records`, required: true, help: "This decides what they can see. Only records without a login are listed." }],
          send: (v) => api.post(`/users/${r.id}/link`, v) }) });
        add(r.status === "active", post("Disable account", `/users/${r.id}/disable`, "Account disabled"));
        add(r.status === "disabled", post("Enable account", `/users/${r.id}/enable`, "Account enabled"));
        break;
      case "applications":
        add(can("create") && r.status === "approved", { label: "Enroll", act: () => ask({ heading: t(`Enroll ${r.applicant_name}`), submit: "Enroll student", done: "Student enrolled",
          fields: [{ name: "admission_no", label: "Admission number", type: "string", required: true }, { name: "section_id", label: "Section", type: "ref", ref: "sections", required: true }],
          send: (v) => api.post(`/applications/${r.id}/enroll`, v) }) });
        break;
      case "students": add(can("view", "results"), { label: "Report card", act: () => go(`/report/${r.id}`) }); break;
      case "exam_papers":
        add(!family && (can("edit", "results") || can("approve")), { label: "Marks", act: () => show(r.title, <MarkSheet paperId={r.id} />) });
        add(!family && can("create", "quizzes"), { label: "Questions", act: () => show(r.title, <ChooseQuestions kind="papers" id={r.id} done={close} />) });
        add(can("approve", "results") && r.status === "approved", post("Publish", `/papers/${r.id}/publish`, "Results published"));
        break;
      case "assignments":
        add(!family && can("create"), { label: "Use again", act: () => ask({ heading: r.title, submit: "Set homework", done: "Homework set", send: (v) => api.post(`/assignments/${r.id}/copy`, v),
          fields: [{ name: "section_id", label: "Section", type: "ref", ref: "sections", required: true }, { name: "due_at", label: "Due at", type: "datetime", required: true }] }) });
        add(user.role === "student", { label: "Hand in", act: () => ask({ heading: r.title, submit: "Hand in", done: "Work handed in",
          fields: [{ name: "answer", label: "Answer", type: "text" }, { name: "file_id", label: "File", type: "file" }], send: (v) => api.post(`/assignments/${r.id}/submit`, v) }) });
        break;
      case "submissions":
        add(can("edit"), { label: "Mark", act: () => ask({ heading: t(`Mark ${r._labels?.student_id ?? "work"}`), submit: "Save marks", done: "Marks saved",
          fields: [{ name: "marks", label: "Marks", type: "decimal", default: r.marks }, { name: "feedback", label: "Feedback", type: "text", default: r.feedback }], send: (v) => api.post(`/submissions/${r.id}/grade`, v) }) });
        break;
      case "payslips":
        add(can("edit") && r.status === "approved", post("Mark as paid", `/payslips/${r.id}/pay`, "Marked as paid"));
        add(true, { label: "Print", act: () => go(`/print/payslips/${r.id}`) });
        break;
      case "fee_structures":
        add(can("create"), post("Bill class", `/fee-structures/${r.id}/bill`, (x) => x.created ? `${x.created} invoices created` : "Every student already has this invoice"));
        break;
      case "invoices":
        if (r.status === "paid") break;
        add(!family && can("create", "payments"), { label: "Record payment", act: () => ask({ heading: `Payment for ${r._labels?.student_id ?? r.title}`,
          submit: "Record payment", done: (x) => `Receipt ${x.receipt_no} created`, send: (v) => api.post(`/invoices/${r.id}/pay`, v),
          fields: PAY.map((f) => f.name === "amount" ? { ...f, default: Math.round((r.amount - r.discount - r.paid) * 100) / 100 } : f) }) });
        add(family && online_payments && can("create", "payments"), { label: "Pay online", act: () => run(() => payOnline(r.id), (x) => `Paid. Receipt ${x.receipt_no}`) });
        break;
      case "payments":
        add(r.status === "received" && can("print"), { label: "Receipt", act: () => go(`/print/payments/${r.id}`) });
        add(r.status === "started", post("Check payment", `/payments/${r.id}/confirm`, (x) => `Paid. Receipt ${x.receipt_no}`, {}));
        break;
      case "certificates": add(can("print"), { label: "Print", act: () => go(`/print/certificates/${r.id}`) }); break;
      case "loans":
        add(can("edit") && !r.returned_on, post("Return book", `/loans/${r.id}/return`, (x) => x.fine ? `Returned ${x.days_late} days late. Fine: ${x.fine}` : "Book returned"));
        break;
      case "books": add(user.role === "student", post("Reserve", "/r/book_reservations", "Reserved. You'll get a message when it is ready", { book_id: r.id })); break;
      case "book_reservations": add(["waiting", "ready"].includes(r.status) && (user.role === "student" || can("edit")), post("Cancel reservation", `/reservations/${r.id}/cancel`, "Reservation cancelled")); break;
      case "meeting_slots": add(!family && can("edit") && r.student_id, post("Cancel booking", `/meetings/${r.id}/cancel`, "Booking cancelled")); break;
      case "consent_forms": add(!family, { label: "Replies", act: () => show(r.title, <FormReplies id={r.id} />) }); break;
      case "complaints":
        add(!family && can("edit"), { label: "Reply", act: () => ask({ heading: r.subject, submit: "Send reply", done: "Reply sent", send: (v) => api.post(`/complaints/${r.id}/answer`, v),
          fields: [{ name: "status", label: "Status", type: "choice", choices: ["open", "in progress", "resolved"], required: true, default: r.status }, { name: "reply", label: "Reply", type: "text", default: r.reply }] }) });
        break;
      case "doubts":
        add(!family && can("edit"), { label: "Answer", act: () => ask({ heading: r.question, submit: "Send answer", done: "Answer sent", send: (v) => api.post(`/doubts/${r.id}/answer`, v),
          fields: [{ name: "answer", label: "Answer", type: "text", required: true, default: r.answer }] }) });
        break;
      case "quizzes":
        add(r.status === "draft" && can("create"), { label: "Questions", act: () => show(r.title, <ChooseQuestions kind="quizzes" id={r.id} done={close} />) });
        add(r.status === "draft" && can("edit"), post("Publish", `/quizzes/${r.id}/publish`, "Quiz published"));
        add(r.status === "published", { label: "Results", act: () => show(r.title, <QuizScores id={r.id} />) });
        break;
      case "visitors": add(can("edit") && !r.departed_at, post("Sign out visitor", `/visitors/${r.id}/sign-out`, "Visitor signed out")); break;
      case "hostel_allocations": add(can("edit") && !r.end_date, post("End stay", `/hostel-allocations/${r.id}/end`, "Stay ended")); break;
    }
    return steps;
  };
}

const WHEN: Field = { name: "created_at", label: "When", type: "datetime", required: false, readonly: true, choices: null, ref: null, default: null, help: null };

/** Lists of people show a face or initials beside the name, which comes first. */
const NAMES: Record<string, string> = { students: "full_name", staff: "full_name", users: "full_name", applications: "applicant_name", guardians: "name", drivers: "name", visitors: "name" };
/** Lists whose main text is long, so it comes first and is cut short. */
const MAIN: Record<string, string> = { questions: "question", doubts: "question", behavior_notes: "note", report_remarks: "remark" };
/** Lists that describe lasting things, so the chosen academic year doesn't apply. */
const LASTING = new Set(["students", "staff", "users", "guardians", "drivers", "applications", "academic_years", "terms", "assets", "leave_balances", "certificates", "questions", "clubs", "health_records"]);

/** Search, filters, sorting, pages, import and export for any list the server describes. */
export function RecordList({ module, list }: { module: Module; list: List }) {
  const { school, schools, user } = useMeta();
  const run = useRun();
  const [url, setUrl] = useSearchParams();
  const [search, setSearch] = useState("");
  const [filters, setFilters] = useState<Record<string, string>>(() => Object.fromEntries(list.fields.filter((f) => url.get(f.name)).map((f) => [f.name, url.get(f.name)!])));
  const [page, setPage] = useState(1);
  const [size, setSize] = useState("25");
  const [sort, setSort] = useState("");
  const [hidden, setHidden] = useState<Set<string>>(new Set());
  const [open, setOpen] = useState<Row | null>(null);
  const [form, setForm] = useState<Row | "new" | null>(null);
  const [removing, setRemoving] = useState<Row | null>(null);
  const [names, setNames] = useState<Record<string, string>>({});
  const [ask, setAsk] = useState<Ask | null>(null);
  const [shown, setShown] = useState<{ heading: string; body: ReactNode } | null>(null);
  const file = useRef<HTMLInputElement>(null);
  const steps = useSteps(module, setAsk, (heading, body) => setShown({ heading, body }), () => setShown(null));
  const q = useDeferredValue(search);
  const { year, past, choose } = useYear();
  const go = useNavigate();
  const dated = list.fields.find((f) => (f.type === "date" || f.type === "datetime") && !LASTING.has(list.key));
  const inYear: Record<string, string> = past && dated ? { [`${dated.name}__from`]: year!.start_date, [`${dated.name}__to`]: dated.type === "datetime" ? `${year!.end_date}T23:59:59` : year!.end_date } : {};
  const params = { q, ...inYear, ...filters };
  const path = `/r/${list.key}${query({ ...params, sort, page, size })}`;
  const { data, error, isFetching, refetch } = useQuery({ queryKey: ["list", list.key, path], queryFn: () => api.get<{ total: number; items: Row[] }>(path), placeholderData: keepPreviousData });

  const can = (a: string) => module.actions.includes(a);
  const write = (letter: string, action: string) => list.write.includes(letter) && can(action);
  const needsSchool = schools.length > 0 && !school && list.key !== "schools" && list.key !== "users";
  const canAdd = list.write.includes("c") && !needsSchool;
  const adding = form === "new" || (canAdd && url.get("new") === "1" && form === null);
  const closeForm = () => { setForm(null); if (url.has("new")) { url.delete("new"); setUrl(url, { replace: true }); } };
  const editable = useEditable(list, form && form !== "new" ? form : undefined);
  // A super administrator picks the school a new account belongs to. For everyone else it's always their own.
  const choosesSchool = list.key === "users" && user.role === "super_admin";
  const schoolRows = useRows("schools", { size: 200, sort: "name" }, choosesSchool);
  const openSchools = schoolRows.items.filter((s) => s.is_active);
  const schoolId = (code: string) => { const s = openSchools.find((x) => x.code === code); return s ? String(s.id) : null; };
  const accountSteps = choosesSchool && adding ? [{ name: "", fields: [
    { name: "school_code", label: "School code", type: "choice", required: true, choices: openSchools.map((s) => s.code), names: Object.fromEntries(openSchools.map((s) => [s.code, `${s.code} (${s.name})`])), clears: ["branch_id"],
      default: school?.code ?? (openSchools.length === 1 ? openSchools[0].code : null), help: "The account will belong to this school." } as FormField,
    ...editable.map((f) => (f.name === "branch_id" ? { ...f, school: (v: Record<string, any>) => schoolId(v.school_code) } : f))] }] : undefined;
  const byName = (f: Field) => (f.name === (NAMES[list.key] ?? MAIN[list.key]) ? 0 : 1);
  const view = (r: Row) => (list.key === "students" || list.key === "staff" ? go(`/people/${list.key}/${r.id}`) : setOpen(r));
  const possible = [...[...list.fields].sort((a, b) => byName(a) - byName(b)).filter((f) => (f.type !== "text" || f.name === MAIN[list.key]) && f.type !== "json" && !f.name.startsWith("option_")).slice(0, 7).map((f) => ({ ...f, label: labelOf(f) })), ...(list.key === "audit_logs" ? [WHEN] : [])];
  const choices = list.fields.filter((f) => f.type === "choice"), more = list.fields.filter((f) => f.type === "ref" && ["sections", "classes", "subjects", "branches", "staff", "exams", "routes", "hostel_rooms", "items", "books"].includes(f.ref!));
  const extra = [...more.map((f) => f.name), ...(dated ? [`${dated.name}__from`, `${dated.name}__to`] : [])].filter((n) => filters[n]).length;
  const setFilter = (name: string, v: string) => change(() => setFilters((x) => ({ ...x, [name]: v })));
  const single = singular(list.title);
  const filtered = !!q || Object.values(filters).some(Boolean);
  const pages = Math.max(1, Math.ceil((data?.total ?? 0) / Number(size)));
  const change = (f: () => void) => { f(); setPage(1); };
  const flip = (name: string) => change(() => setSort(sort === name ? `-${name}` : sort === `-${name}` ? "" : name));

  const decide = (r: Row, small = true) => list.approval && r.status === list.approval ? <>
    {can("approve") && <Act size={small ? "sm" : "default"} onClick={async () => { await run(() => api.post(`/r/${list.key}/${r.id}/approve`), "Approved"); setOpen(null); }}>Approve</Act>}
    {can("reject") && <Act size={small ? "sm" : "default"} variant="outline" onClick={async () => { await run(() => api.post(`/r/${list.key}/${r.id}/reject`), "Rejected"); setOpen(null); }}>Reject</Act>}</> : null;

  const columns: Column<Row>[] = [
    ...possible.filter((f) => !hidden.has(f.name)).map((f, i): Column<Row> => {
      const num = f.type === "decimal" || f.type === "int";
      const Arrow = sort === f.name ? ArrowUp : sort === `-${f.name}` ? ArrowDown : ChevronsUpDown;
      return {
        label: f.label, num,
        head: <button type="button" onClick={() => flip(f.name)} className="-mx-1 inline-flex items-center gap-1 rounded px-1 hover:text-primary focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none">{f.label}<Arrow className="size-3.5 opacity-50" aria-hidden /><span className="sr-only">{sort === f.name ? "sorted ascending" : sort === `-${f.name}` ? "sorted descending" : "sort"}</span></button>,
        cell: (r) => i === 0 ? <button type="button" className="group inline-flex items-center gap-3 rounded text-left font-medium text-link focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none" onClick={() => view(r)}>{NAMES[list.key] && <Avatar name={String(r[f.name])} photo={r._photo} />}<span className={cn("group-hover:underline", f.name === MAIN[list.key] && "line-clamp-2 max-w-md whitespace-normal")}><Value field={f.type === "file" ? { ...f, type: "string" } : f} row={r} /></span></button> : <Value field={f} row={r} />,
      };
    }),
    { label: "Actions", actions: true, cell: (r) => {
      const more = steps(list, r);
      return <div className="flex items-center justify-end gap-2">{decide(r)}
        {more[0] && <Act size="sm" variant="outline" onClick={more[0].act}>{more[0].label}</Act>}
        <DropdownMenu modal={false}><DropdownMenuTrigger asChild><Button variant="ghost" size="icon-sm" aria-label="More actions"><MoreHorizontal /></Button></DropdownMenuTrigger>
          <DropdownMenuContent align="end">
            <DropdownMenuItem onSelect={() => view(r)}><Eye />View details</DropdownMenuItem>
            {write("e", "edit") && <DropdownMenuItem onSelect={() => setForm(r)}><Pencil />Edit</DropdownMenuItem>}
            {more.slice(1).map((s) => <DropdownMenuItem key={s.label} onSelect={() => void s.act()}>{s.label}</DropdownMenuItem>)}
            {write("d", "delete") && <><DropdownMenuSeparator /><DropdownMenuItem variant="destructive" onSelect={() => setRemoving(r)}><Trash2 />Delete</DropdownMenuItem></>}
          </DropdownMenuContent></DropdownMenu></div>;
    } },
  ];
  // Beside the name, so it is in view without scrolling a wide table.
  if (choosesSchool) columns.splice(1, 0, { label: "School", cell: (r) => schools.find((s) => s.id === r.school_id)?.name ?? "–" });

  return (
    <>
      <div className="mb-4 flex flex-wrap items-center gap-2">
        <div className="relative w-full sm:w-72 xl:max-2xl:w-52"><Search className="absolute top-2.5 left-3 size-4 text-muted-foreground" aria-hidden />
          <Input type="search" className="bg-card pl-9" placeholder={`Search ${list.title.toLowerCase()}`} aria-label={`Search ${list.title.toLowerCase()}`} value={search} onChange={(e) => change(() => setSearch(e.target.value))} /></div>
        {choices.map((f) => <Choice key={f.name} className="w-auto" label={`Filter by ${f.label.toLowerCase()}`} empty={`${f.label}: all`} value={filters[f.name] ?? ""} options={f.choices!} onChange={(v) => change(() => setFilters({ ...filters, [f.name]: v }))} />)}
        {(more.length > 0 || dated) && <Popover><PopoverTrigger asChild><Button variant="outline" className="bg-card"><SlidersHorizontal />More filters{extra > 0 && <b className="rounded bg-primary px-1.5 text-xs text-white">{extra}</b>}</Button></PopoverTrigger>
          <PopoverContent align="start" className="grid w-[min(20rem,90vw)] gap-4">{more.map((f) => <div key={f.name} className="grid gap-1.5"><Label>{f.label}</Label><Picker key={filters[f.name] ? "set" : "none"} list={f.ref!} label={names[f.name]} value={Number(filters[f.name]) || null} onChange={(id, label) => { setNames({ ...names, [f.name]: label ?? "" }); setFilter(f.name, id ? String(id) : ""); }} /></div>)}
            {dated && <div className="grid gap-1.5"><Label>{dated.label}</Label><DatePicker label="From" value={filters[`${dated.name}__from`]?.slice(0, 10) || null} onChange={(d) => setFilter(`${dated.name}__from`, d ?? "")} /><DatePicker label="To" value={filters[`${dated.name}__to`]?.slice(0, 10) || null} onChange={(d) => setFilter(`${dated.name}__to`, d ? (dated.type === "datetime" ? `${d}T23:59:59` : d) : "")} /></div>}</PopoverContent></Popover>}
        {past && dated && <Button variant="secondary" onClick={() => choose("")}>{year!.name}<X aria-label="Go back to this year" /></Button>}
        {filtered && <Button variant="ghost" onClick={() => change(() => { setSearch(""); setFilters({}); })}>Clear</Button>}
        <div className="ml-auto flex flex-wrap items-center gap-2 max-sm:ml-0">
        <DropdownMenu><DropdownMenuTrigger asChild><Button variant="outline" size="icon" aria-label="Choose columns" className="max-md:hidden"><Columns3 /></Button></DropdownMenuTrigger>
          <DropdownMenuContent align="end">{possible.slice(1).map((f) => <DropdownMenuCheckboxItem key={f.name} checked={!hidden.has(f.name)} onSelect={(e) => e.preventDefault()}
            onCheckedChange={(on) => { const n = new Set(hidden); on ? n.delete(f.name) : n.add(f.name); setHidden(n); }}>{f.label}</DropdownMenuCheckboxItem>)}</DropdownMenuContent></DropdownMenu>
        {can("export") && <Act variant="outline" onClick={() => run(() => api.save("GET", `/r/${list.key}/export${query(params)}`, `${list.key}.csv`))}><Download />Export</Act>}
        {canAdd && can("import") && <>
          <input ref={file} type="file" accept=".csv" hidden onChange={(e) => { const f = e.target.files?.[0]; e.target.value = ""; if (f) run(() => api.upload(`/r/${list.key}/import`, f), (r) => `${r.created} rows imported`); }} />
          <Button variant="outline" onClick={() => setShown({ heading: `Import ${list.title.toLowerCase()}`, body: (
            <div className="grid gap-4"><p>Choose a CSV file whose first row has these column names. If any row has a problem, nothing is imported.</p>
              <ul className="grid max-h-64 gap-1.5 overflow-y-auto rounded-xl bg-muted p-4 text-sm">{editable.map((f) => <li key={f.name}><code className="font-semibold">{f.name}</code> <span className="text-muted-foreground">{[f.required && "required", f.type === "ref" && "record number", f.choices?.join(", ")].filter(Boolean).join("; ")}</span></li>)}</ul>
              <Button className="justify-self-end" onClick={() => { setShown(null); file.current?.click(); }}>Choose file</Button></div>) })}><Upload />Import</Button></>}
        {canAdd && <Button onClick={() => setForm("new")}><Plus />{`Add ${single}`}</Button>}</div>
      </div>
      {needsSchool && <Hint>Choose a school at the top of the page to add records.</Hint>}
      {error ? <Empty action={<Button variant="outline" onClick={() => refetch()}>Try again</Button>}>{error.message}</Empty> : !data ? <Loading rows={6} />
        : !data.items.length ? <Empty icon={ICONS[module.key]} action={!filtered && canAdd && <Button onClick={() => setForm("new")}><Plus />{`Add ${single}`}</Button>}>{filtered ? "Nothing matches these filters." : `No ${list.title.toLowerCase()} yet.`}</Empty>
        : <Records columns={columns} rows={data.items} keyOf={(r) => r.id} busy={isFetching} />}
      {data && data.total > 0 && (
        <nav className="mt-4 flex flex-wrap items-center justify-between gap-3 text-sm text-muted-foreground" aria-label="Pages">
          <span>{(page - 1) * Number(size) + 1}–{Math.min(page * Number(size), data.total)} of {data.total.toLocaleString(locale())}</span>
          <div className="flex items-center gap-2">
            <Choice className="w-auto" label="Rows per page" value={size} options={["10", "25", "50", "100"]} names={{ 10: "10 rows", 25: "25 rows", 50: "50 rows", 100: "100 rows" }} onChange={(v) => change(() => setSize(v))} />
            <Button variant="outline" size="icon" aria-label="Previous page" disabled={page <= 1} onClick={() => setPage(page - 1)}><ChevronLeft /></Button>
            {[...new Set([1, page - 1, page, page + 1, pages])].filter((n) => n >= 1 && n <= pages).map((n, i, all) => <span key={n} className="contents">{i > 0 && n - all[i - 1] > 1 && <span aria-hidden className="max-sm:hidden">…</span>}
              <Button variant={n === page ? "default" : "outline"} size="icon" aria-label={`Page ${n}`} aria-current={n === page ? "page" : undefined} className={n === page ? "w-auto min-w-9 px-2 tabular-nums" : "w-auto min-w-9 px-2 tabular-nums max-sm:hidden"} onClick={() => setPage(n)}>{n}</Button></span>)}
            <Button variant="outline" size="icon" aria-label="Next page" disabled={page >= pages} onClick={() => setPage(page + 1)}><ChevronRight /></Button>
          </div></nav>)}

      {open && <Modal heading={title(single)} onClose={() => setOpen(null)}>
        <Facts items={[...list.fields.map((f): [string, ReactNode] => [labelOf(f), <Value field={f} row={open} />]), ["Record number", open.id], ["Added", <Value field={WHEN} row={open} />]]} />
        <footer className="flex flex-wrap justify-end gap-2">
          {write("d", "delete") && <Button variant="ghost" className="mr-auto text-bad" onClick={() => { setRemoving(open); setOpen(null); }}><Trash2 />Delete</Button>}
          {steps(list, open).map((s) => <Act key={s.label} variant="outline" onClick={() => { setOpen(null); return s.act(); }}>{s.label}</Act>)}{decide(open, false)}
          {write("e", "edit") && <Button onClick={() => { setForm(open); setOpen(null); }}><Pencil />Edit</Button>}
        </footer></Modal>}
      {(adding || form) && <Modal heading={adding ? `Add ${single}` : `Edit ${single}`} onClose={closeForm}>
        {choosesSchool && adding && schoolRows.loading ? <Loading /> : <SmartForm fields={editable} steps={accountSteps} initial={adding ? undefined : (form as Row)} submit={adding ? `Add ${single}` : "Save changes"} onSubmit={async ({ school_code, ...v }) => {
          if (await run(() => adding ? api.post(`/r/${list.key}`, v, school_code ? schoolId(school_code)! : undefined) : api.patch(`/r/${list.key}/${(form as Row).id}`, v), adding ? "Added" : "Saved")) closeForm();
        }} />}</Modal>}
      {removing && <Modal heading={`Delete this ${single}?`} onClose={() => setRemoving(null)}>
        <p><b><Value field={possible[0]} row={removing} /></b> will be deleted. This can't be undone.</p>
        <footer className="flex justify-end gap-2"><Button variant="outline" onClick={() => setRemoving(null)}>Keep it</Button>
          <Act variant="destructive" onClick={async () => { await run(() => api.del(`/r/${list.key}/${removing.id}`), "Deleted"); setRemoving(null); }}>Delete</Act></footer></Modal>}
      {ask && <Modal heading={ask.heading} onClose={() => setAsk(null)}><SmartForm fields={ask.fields} submit={ask.submit} onSubmit={async (v) => { if (await run(() => ask.send(v), ask.done)) setAsk(null); }} /></Modal>}
      {shown && <Modal heading={shown.heading} wide={["exam_papers", "quizzes", "consent_forms"].includes(list.key)} onClose={() => setShown(null)}>{shown.body}</Modal>}
    </>
  );
}
