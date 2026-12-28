/** Answers the same requests as the FastAPI server, using the fictional records in data.ts. Nothing leaves the browser. */
import type { Field, Row } from "@/api";
import { attendance, byId, CHILDREN, day, inSection, iso, label, ME, PORTRAIT, replace, rows, SCHOOL, schoolDays, score, STUDENTS, TODAY, weekday } from "./data";
import source from "./meta.json";

type Body = Record<string, any>;
const roles = source.roles as unknown as Record<string, Record<string, { a: string[]; l: Record<string, string> }>>;
const perms = source.permissions as { grid: Record<string, Record<string, string>> };
const portraits = import.meta.glob<string>("../assets/people/*.jpg", { eager: true, import: "default", query: "?url" });
const portrait = (staff?: number | null) => (staff && PORTRAIT[staff] ? portraits[`../assets/people/${PORTRAIT[staff]}.jpg`] : undefined);
class Stop extends Error { constructor(public status: number, message: string) { super(message); } }
const stop = (message: string, status = 400): never => { throw new Stop(status, message); };
/** Pictures chosen in the demo, by role. They last until the page reloads. */
const chosen = new Map<string, string | null>();
const dataUrl = (file: Blob) => new Promise<string>((done, fail) => { const r = new FileReader(); r.onload = () => done(r.result as string); r.onerror = () => fail(r.error); r.readAsDataURL(file); });
const NOT_HERE = "This action isn't part of the demo. It works when you sign in to your own school.";

const fields: Record<string, Field[]> = Object.fromEntries(source.modules.flatMap((m) => m.lists.map((l) => [l.key, l.fields as unknown as Field[]])));
const PEOPLE: Record<string, { name: string; username: string }> = {
  super_admin: { name: "System Administrator", username: "system.administrator" }, parent: { name: "Rahul Sharma", username: "rahul.sharma" }, student: { name: "Aarav Sharma", username: "aarav.sharma" },
};
const person = (role: string) => { const id = ME[role as keyof typeof ME]; return id ? { id, name: label("staff", id).replace(/ \(.*/, ""), username: byId("users", id)!.username } : { id: { parent: 139, student: 140 }[role] ?? 141, ...PEOPLE[role] }; };
const mySections = () => rows("teaching_assignments").filter((t) => t.staff_id === ME.teacher).map((t) => t.section_id as number);
const kids = (role: string) => (role === "student" ? CHILDREN.slice(0, 1) : CHILDREN);

/** Keep each role to the records it may see, as the real server does. */
function scope(role: string, key: string): Row[] {
  const all = rows(key);
  if (["school_admin", "principal", "vice_principal", "super_admin"].includes(role) || !all.length) return all;
  const has = (f: string) => fields[key]?.some((x) => x.name === f);
  if (role === "parent" || role === "student") {
    const mine = kids(role), sections = mine.map((id) => byId("students", id)!.section_id);
    if (key === "students") return all.filter((r) => mine.includes(r.id));
    if (key === "announcements" || key === "events") return all;
    if (key === "routes") { const r = rows("route_students").filter((x) => mine.includes(x.student_id)).map((x) => x.route_id); return all.filter((x) => r.includes(x.id)); }
    if (has("student_id")) return all.filter((r) => mine.includes(r.student_id));
    if (has("section_id")) return all.filter((r) => sections.includes(r.section_id));
    return all;
  }
  const me = ME[role as keyof typeof ME];
  if (["leave_requests", "leave_balances", "payslips", "salary_structures", "staff_attendance"].includes(key) && role !== "accountant") return all.filter((r) => r.staff_id === me);
  if (role === "teacher") {
    const mine = new Set(mySections());
    if (key === "students") return all.filter((r) => mine.has(r.section_id));
    if (key === "sections") return all.filter((r) => mine.has(r.id));
    if (key === "timetable_slots" || key === "teaching_assignments") return all.filter((r) => r.staff_id === me);
    if (key === "exam_papers" || key === "assignments") return all.filter((r) => mine.has(r.section_id) && r.subject_id === 2);
    if (key === "submissions") { const a = new Set(scope(role, "assignments").map((x) => x.id)); return all.filter((r) => a.has(r.assignment_id)); }
    if (has("section_id")) return all.filter((r) => mine.has(r.section_id));
    if (has("student_id")) return all.filter((r) => mine.has(byId("students", r.student_id)?.section_id));
  }
  if (role === "hostel_warden" && (key === "students" || key === "guardians")) { const live = new Set(rows("hostel_allocations").map((a) => a.student_id)); return all.filter((r) => live.has(key === "students" ? r.id : r.student_id)); }
  return all;
}

const dress = (key: string) => (r: Row): Row => {
  const _labels: Record<string, string> = {};
  for (const f of fields[key] ?? []) if (f.ref && r[f.name]) _labels[f.name] = f.ref === "files" ? "Attachment" : label(f.ref, r[f.name]);
  const _photo = key === "staff" ? portrait(r.id) : key === "users" && r.id <= 138 ? portrait(r.id) : undefined;
  return { ...r, _labels, ...(_photo ? { _photo } : {}) };
};
const RESERVED = new Set(["q", "sort", "page", "size"]);
function list(role: string, key: string, p: URLSearchParams) {
  if (!fields[key]) stop("Not found.", 404);
  let found = scope(role, key);
  for (const [name, value] of p) {
    if (RESERVED.has(name) || !value) continue;
    const [f, op] = name.split("__"), date = fields[key].find((x) => x.name === f)?.type === "date" || value.length === 10;
    const read = (r: Row) => { const v = r[f]; return typeof v === "string" && v.includes("T") && date ? iso(new Date(v)) : v; };
    const want = !date && value.includes("T") ? new Date(value).toISOString() : value;
    found = found.filter((r) => { const v = read(r); return op === "from" ? v && v >= want : op === "to" ? v && v <= want : String(v) === value; });
  }
  const q = p.get("q")?.trim().toLowerCase();
  if (q) {
    const text = fields[key].filter((f) => f.type === "string" || f.type === "text").map((f) => f.name), link = fields[key].filter((f) => f.ref === "students" || f.ref === "staff");
    found = found.filter((r) => text.some((f) => r[f] && String(r[f]).toLowerCase().includes(q)) || link.some((f) => label(f.ref!, r[f.name]).toLowerCase().includes(q)) || (key === "sections" && label(key, r.id).toLowerCase().includes(q)));
  }
  const sort = p.get("sort");
  if (sort) {
    const name = sort.replace("-", ""), up = sort.startsWith("-") ? -1 : 1, ref = fields[key].find((f) => f.name === name)?.ref;
    const value = (r: Row) => (ref ? label(ref, r[name]) : r[name]);
    found = found.map((r) => [value(r), r] as const).sort(([a], [b]) => (a === b ? 0 : a === null || a === undefined || a === "" ? 1 : b === null || b === undefined || b === "" ? -1 : (typeof a === "string" ? a.localeCompare(String(b), undefined, { numeric: true }) : a < b ? -1 : 1) * up)).map(([, r]) => r);
  }
  return found;
}
const add = (key: string, r: Body): Row => { const all = rows(key), row = { school_id: 1, created_at: new Date().toISOString(), ...r, id: Math.max(0, ...all.slice(0, 1).map((x) => x.id), all.length, ...all.slice(-1).map((x) => x.id)) + 1 } as Row; replace(key, [row, ...all]); return row; };
const edit = (key: string, id: number, change: Body): Row => { const old = byId(key, id) ?? stop("Not found.", 404); const next = { ...(old as Row), ...change }; replace(key, rows(key).map((r) => (r.id === id ? next : r))); return next; };

const grade = (p: number) => rows("grade_bands").find((b) => p >= b.min_percent)?.grade ?? "F";
const roll = new Map<string, string>();
const statusOf = (kind: string, id: number, date: string): string | null => roll.get(`${kind}${id}${date}`) ?? (kind === "student" ? attendance(id, date) : rows(kind === "staff" ? "staff_attendance" : "hostel_attendance").find((r) => (r.staff_id ?? r.student_id) === id && r.date === date)?.status ?? null);
const marksIn = new Map<string, Body>();
const markOf = (paper: Row, student: number): Body => marksIn.get(`${paper.id}-${student}`) ?? { marks: paper.status === "draft" ? null : score(student, paper.subject_id, paper.exam_id), absent: false, remark: null };

function card(id: number) {
  const s = byId("students", id) ?? stop("Not found.", 404), days = schoolDays(60).map((d) => statusOf("student", id, d));
  const count = (x: string) => days.filter((d) => d === x).length, present = count("present"), late = count("late");
  const exams = rows("exams").map((e) => {
    const subjects = rows("exam_papers").filter((p) => p.exam_id === e.id && p.section_id === s.section_id && p.status === "published").reverse().map((p) => { const m = markOf(p, id); return { subject: label("subjects", p.subject_id), marks: m.marks, max: p.max_marks, absent: m.absent, grade: grade(m.marks ?? 0), passed: (m.marks ?? 0) >= p.pass_marks, remark: m.remark }; });
    const total = subjects.reduce((t, x) => t + (x.marks ?? 0), 0), out_of = subjects.length * 100, percent = out_of ? Math.round((1000 * total) / out_of) / 10 : 0;
    return { id: e.id, name: e.name, subjects, total, out_of, percent, grade: grade(percent), passed: subjects.every((x) => x.passed) };
  }).filter((e) => e.subjects.length);
  return { student: { id, name: s.full_name, number: s.admission_no, section: label("sections", s.section_id) }, attendance: { absent: count("absent"), late, present, days: days.length, percent: Math.round((1000 * (present + late)) / days.length) / 10 }, exams };
}
const owed = (r: Row) => r.amount - r.discount - r.paid;

function dashboard(role: string) {
  if (role === "super_admin") return { stats: [{ label: "Schools", value: rows("schools").length, module: "school_profile" }, { label: "Accounts", value: rows("users").length, module: "users" }], tasks: [{ module: "registration", count: registrations().length, text: "accounts to activate" }], attendance: [] };
  const open = rows("invoices").filter((i) => i.status !== "paid"), late = open.filter((i) => i.due_date < TODAY), active = rows("students").filter((s) => s.status === "active").length;
  const rate = (date: string) => { let present = 0; for (let i = 1; i <= STUDENTS; i++) if (["present", "late"].includes(statusOf("student", i, date)!)) present++; return { date, marked: STUDENTS, present }; };
  const trend = schoolDays(14).map(rate), now = trend.at(-1)!;
  const all = [
    { label: "Active students", value: active, module: "students" }, { label: "Active staff", value: rows("staff").filter((s) => s.status === "active").length, module: "staff" },
    { label: "Present today", value: `${((100 * now.present) / now.marked).toFixed(1)}%`, module: "student_attendance" },
    { label: "Fees outstanding", value: open.reduce((t, i) => t + owed(i), 0), money: true, module: "fees" }, { label: "Fees overdue", value: late.reduce((t, i) => t + owed(i), 0), money: true, module: "fees" }];
  const count = (key: string, status: string) => rows(key).filter((r) => r.status === status).length;
  const tasks = [
    { module: "admissions", count: count("applications", "pending"), text: "applications to review" }, { module: "leave", count: count("leave_requests", "pending"), text: "leave requests to decide" }, { module: "results", count: count("exam_papers", "submitted"), text: "mark sheets to approve" },
    { module: "payroll", count: count("payslips", "pending"), text: "payslips to approve" }, { module: "library", count: rows("loans").filter((l) => !l.returned_on && l.due_on < TODAY).length, text: "books overdue" }, { module: "inventory", count: rows("items").filter((i) => i.quantity <= i.reorder_level).length, text: "items to reorder" }].filter((t) => t.count && roles[role][t.module]);
  return { stats: all.filter((s) => roles[role][s.module]), tasks, attendance: roles[role].student_attendance ? trend : [] };
}
const registrations = () => rows("users").filter((u) => u.status === "pending");

function statement(start: string, end: string) {
  const inside = (d: string) => d >= start && d <= end, sums: Record<string, Record<string, number>> = { income: {}, expense: {} };
  const paid = rows("payments").filter((p) => p.status === "received" && inside(iso(new Date(p.paid_at))));
  sums.income["Student fees"] = paid.reduce((t, p) => t + p.amount, 0);
  for (const e of rows("ledger_entries")) if (inside(e.date)) sums[e.kind][e.category] = (sums[e.kind][e.category] ?? 0) + e.amount;
  const lines = (k: string) => Object.entries(sums[k]).map(([category, amount]) => ({ category, amount })).sort((a, b) => b.amount - a.amount), total = (k: string) => lines(k).reduce((t, l) => t + l.amount, 0);
  return { income: lines("income"), expense: lines("expense"), total_income: total("income"), total_expense: total("expense"), net: total("income") - total("expense"), unreconciled_payments: paid.filter((p) => !p.reconciled).slice(0, 30).map(dress("payments")), unreconciled_entries: rows("ledger_entries").filter((e) => !e.reconciled && inside(e.date)).length };
}
function portal(role: string) {
  const now = weekday(TODAY), slots = (test: (r: Row) => boolean) => rows("timetable_slots").filter((s) => s.weekday === now && test(s)).sort((a, b) => a.start_time.localeCompare(b.start_time)).map(dress("timetable_slots"));
  if (role === "teacher") return {
    day: now, today: slots((s) => s.staff_id === ME.teacher), papers: scope(role, "exam_papers").filter((p) => p.status === "draft" && p.date <= TODAY).map(dress("exam_papers")),
    to_grade: scope(role, "submissions").filter((s) => s.marks === null).map(dress("submissions")), sections: mySections().map((id, i) => ({ id, name: label("sections", id), marked: i % 3 !== 2 || roll.has(`student${inSection(id)[0]?.id}${TODAY}`) })) };
  return { day: now, children: kids(role).map((id) => { const s = byId("students", id)!; return { id, ...card(id), today: slots((x) => x.section_id === s.section_id),
    homework: rows("assignments").filter((a) => a.section_id === s.section_id && a.due_at > new Date().toISOString()).map((a) => ({ ...dress("assignments")(a), submitted: rows("submissions").some((x) => x.assignment_id === a.id && x.student_id === id) })),
    invoices: rows("invoices").filter((i) => i.student_id === id && i.status !== "paid").map(dress("invoices")) }; }) };
}
let inbox = [
  { id: 1, title: "Staff meeting on Thursday", body: "We meet in the main hall at 3:00 PM to review the final exam plan.", at: new Date(Date.now() - 42 * 60_000).toISOString(), read: false, for: "staff" },
  { id: 2, title: "Bus route 4 timing", body: "Route 4 will leave ten minutes earlier from Monday.", at: new Date(Date.now() - 5 * 3600_000).toISOString(), read: false, for: "all" },
  { id: 3, title: "Final exam syllabus", body: "The syllabus is ready. Subject teachers have shared it with each section.", at: new Date(Date.now() - 30 * 3600_000).toISOString(), read: true, for: "all" },
];
const messages = (role: string) => inbox.filter((i) => i.for === "all" || !["parent", "student"].includes(role)).map(({ for: _, ...i }) => i);

function print(kind: string, id: number) {
  const r = byId(kind, id) ?? stop("Not found.", 404), s = byId("schools", 1)!, money = (n: number) => `INR ${n.toLocaleString("en-IN", { minimumFractionDigits: 2 })}`, long = (d: string) => new Date(d).toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric" });
  const school = { name: s.name, motto: s.motto, address: s.address, phone: s.phone, email: s.email, logo_url: null, currency: "INR" }, base = { school, body: null as string | null, layout: "page" };
  if (kind === "payments") { const st = byId("students", r.student_id)!, inv = byId("invoices", r.invoice_id)!; return { ...base, title: "Fee receipt", number: r.receipt_no, fields: [["Student", st.full_name], ["Admission number", st.admission_no], ["For", inv.title], ["Amount received", money(r.amount)], ["Method", r.method], ["Reference", r.reference ?? "None"], ["Date", long(r.paid_at)], ["Balance on this invoice", money(owed(inv))]] }; }
  if (kind === "payslips") return { ...base, title: `Payslip for ${r.month}`, number: null, fields: [["Name", label("staff", r.staff_id)], ["Basic pay", money(r.basic)], ["Allowances", money(r.allowances)], ["Deductions", money(r.deductions)], ["Net pay", money(r.net)], ["Status", r.status]] };
  const st = byId("students", r.student_id)!; const idCard = r.kind === "id card";
  return { ...base, layout: idCard ? "card" : "page", title: idCard ? "Student ID card" : r.kind.replace(/^./, (c: string) => c.toUpperCase()), number: r.serial_no, body: idCard ? null : `This is to certify that ${st.full_name}, admission number ${st.admission_no}, is a student of ${label("sections", st.section_id)} at ${s.name}.`, fields: [["Name", st.full_name], ["Admission number", st.admission_no], ["Class", label("sections", st.section_id)], ["Date of birth", long(st.date_of_birth)], ["Issued", long(r.issued_on)]] };
}
const csv = (key: string, found: Row[]) => { const f = fields[key], cell = (v: unknown) => { const s = v === null || v === undefined ? "" : String(v); return /[",\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s; }; return [f.map((x) => x.name).join(","), ...found.map((r) => f.map((x) => cell(x.ref ? label(x.ref, r[x.name]) : r[x.name])).join(","))].join("\n"); };

function answer(role: string, method: string, url: URL, b: Body): unknown {
  const path = url.pathname, p = url.searchParams, parts = path.slice(1).split("/"), id = Number(parts[1]);
  const is = (pattern: RegExp, m = "POST") => method === m && pattern.test(path);
  if (parts[0] === "r") {
    const key = parts[1], row = Number(parts[2]);
    if (method === "GET") {
      if (parts[2] === "options") return list(role, key, p).slice(0, 30).map((r) => ({ id: r.id, label: label(key, r.id) }));
      if (parts[2] === "export") return csv(key, list(role, key, p));
      const found = list(role, key, p), size = Number(p.get("size") ?? 25), page = Number(p.get("page") ?? 1);
      return { total: found.length, items: found.slice((page - 1) * size, page * size).map(dress(key)) };
    }
    if (parts[2] === "import") stop(NOT_HERE);
    if (parts[3] === "approve" || parts[3] === "reject") return edit(key, row, { status: `${parts[3]}${parts[3] === "approve" ? "d" : "ed"}` });
    if (method === "POST") {
      const defaults = Object.fromEntries(fields[key].map((f) => [f.name, f.default ?? null]));
      if (key === "announcements" && !b.publish_on) b = { ...b, publish_on: TODAY };
      return add(key, { ...defaults, ...b, ...(key === "leave_requests" && role !== "school_admin" ? { staff_id: ME[role as keyof typeof ME] } : {}) });
    }
    if (method === "PATCH") return edit(key, row, b);
    if (method === "DELETE") return void replace(key, rows(key).filter((r) => r.id !== row));
  }
  if (method === "GET") switch (parts[0]) {
    case "meta": {
      const mine = roles[role], modules = source.modules.filter((m) => mine[m.key]).map((m) => ({ ...m, actions: mine[m.key].a, lists: m.lists.filter((l) => l.key in mine[m.key].l).map((l) => ({ ...l, write: mine[m.key].l[l.key] })) }));
      const photo = chosen.has(role) ? chosen.get(role) : portrait(ME[role as keyof typeof ME]);
      return { user: { ...person(role), role, photo }, school: SCHOOL, schools: role === "super_admin" ? rows("schools").map((s) => ({ id: s.id, name: s.name })) : [], modules, today: TODAY, channels: { in_app: true, email: true, sms: false, whatsapp: false }, online_payments: false, unread: messages(role).filter((i) => !i.read).length };
    }
    case "dashboard": return dashboard(role);
    case "portal": return portal(role);
    case "inbox": return messages(role);
    case "report-card": return card(id);
    case "print": return print(parts[1], Number(parts[2]));
    case "permissions": return source.permissions;
    case "registrations": return registrations();
    case "locked-accounts": return [{ id: 57, name: byId("users", 57)!.full_name, username: byId("users", 57)!.username, failed_attempts: 5, locked_until: new Date(Date.now() + 9 * 60_000).toISOString() }].filter(() => !roll.has("unlocked"));
    case "transport": return rows("vehicle_positions").map(dress("vehicle_positions"));
    case "accounting": return statement(p.get("start")!, p.get("end")!);
    case "branches": return rows("branches").map((br) => { const own = rows("students").filter((s) => s.branch_id === br.id && s.status === "active"), ids = new Set(own.map((s) => s.id)), here = own.filter((s) => ["present", "late"].includes(statusOf("student", s.id, TODAY)!)).length; return { branch: br.name, students: own.length, staff: rows("staff").filter((s) => s.branch_id === br.id).length, attendance: Math.round((1000 * here) / Math.max(own.length, 1)) / 10, outstanding: rows("invoices").filter((i) => ids.has(i.student_id)).reduce((t, i) => t + owed(i), 0) }; });
    case "attendance": {
      const kind = parts[1], date = p.get("date")!, section = Number(p.get("section_id")), hostel = Number(p.get("hostel_id"));
      const people = kind === "staff" ? rows("staff") : kind === "student" ? inSection(section) : rows("hostel_allocations").filter((a) => !a.end_date && (!hostel || byId("hostel_rooms", a.room_id)?.hostel_id === hostel)).map((a) => byId("students", a.student_id)!);
      return people.map((x) => ({ id: x.id, name: x.full_name, number: x.admission_no ?? x.employee_no, status: statusOf(kind, x.id, date), note: null }));
    }
    case "papers": { const paper = byId("exam_papers", id)!; return { paper: dress("exam_papers")(paper), students: inSection(paper.section_id).map((s) => ({ id: s.id, name: s.full_name, number: s.admission_no, ...markOf(paper, s.id) })) }; }
    case "auth": { const me = person(role); return { can_edit: ["school_admin", "super_admin"].includes(role), school: SCHOOL.name, member_since: `${day(-420)}T09:00:00Z`, last_login_at: new Date().toISOString(), username: me.username, full_name: me.name, email: `${me.username}@greenfield.example`, phone: null, email_verified: true, phone_verified: false, channels: { in_app: true, email: true, sms: false, whatsapp: false }, sessions: [{ id: 1, device: navigator.userAgent, ip: "10.0.0.12", last_seen_at: new Date().toISOString(), created_at: new Date().toISOString(), current: true }, { id: 2, device: "iPhone Safari/", ip: "10.0.0.31", last_seen_at: new Date(Date.now() - 26 * 3600_000).toISOString(), created_at: new Date().toISOString(), current: false }] }; }
    case "users": { const u = byId("users", id)!, kind = ["parent", "student"].includes(u.role) ? "students" : "staff", q = (p.get("q") ?? "").toLowerCase(); return rows(kind).map((r) => ({ id: r.id, label: label(kind, r.id) })).filter((r) => r.label.toLowerCase().includes(q)).slice(0, 30); }
    case "files": return "This is a sample attachment from the EduSphere demo.";
  }
  if (is(/^\/pictures$/)) return { url: b.picture };
  if (is(/^\/auth\/photo$/)) { chosen.set(role, b.picture); return { url: b.picture }; }
  if (is(/^\/auth\/photo$/, "DELETE")) { chosen.set(role, null); return; }
  if (is(/^\/attendance\//, "PUT")) { for (const e of b.entries) roll.set(`${parts[1]}${e.id}${b.date}`, e.status); return {}; }
  if (is(/^\/papers\/\d+\/marks$/, "PUT")) { for (const e of b.entries) marksIn.set(`${id}-${e.id}`, e); if (b.submit) edit("exam_papers", id, { status: "submitted" }); return {}; }
  if (is(/^\/permissions$/, "PUT")) { perms.grid[b.role] = { ...perms.grid[b.role], [b.module]: b.actions }; return {}; }
  if (is(/\/publish$/)) return edit("exam_papers", id, { status: "published" });
  if (is(/^\/applications\/\d+\/enroll$/)) { const a = edit("applications", id, { status: "enrolled" }); return add("students", { admission_no: b.admission_no, full_name: a.applicant_name, section_id: b.section_id, branch_id: 1, date_of_birth: a.date_of_birth, gender: a.gender, phone: null, address: null, blood_group: null, admitted_on: TODAY, status: "active", user_id: null }); }
  if (is(/^\/assignments\/\d+\/submit$/)) return add("submissions", { assignment_id: id, student_id: CHILDREN[0], answer: b.answer ?? null, file_id: null, submitted_at: new Date().toISOString(), marks: null, feedback: null });
  if (is(/^\/submissions\/\d+\/grade$/)) return edit("submissions", id, { marks: b.marks, feedback: b.feedback ?? null });
  if (is(/^\/invoices\/\d+\/pay$/)) {
    const inv = byId("invoices", id)!, left = owed(inv);
    if (!(b.amount > 0) || b.amount > left) stop(`Enter an amount between 1 and ${left}.`, 422);
    edit("invoices", id, { paid: inv.paid + b.amount, status: b.amount === left ? "paid" : "part paid" });
    return add("payments", { receipt_no: `GIS-R${String(rows("payments").length + 1).padStart(6, "0")}`, invoice_id: id, student_id: inv.student_id, amount: b.amount, method: b.method, reference: b.reference ?? null, status: "received", paid_at: new Date().toISOString(), reconciled: false });
  }
  if (is(/^\/payments\/\d+\/reconcile$/)) return edit("payments", id, { reconciled: true });
  if (is(/^\/payslips\/\d+\/pay$/)) return edit("payslips", id, { status: "paid", paid_on: TODAY });
  if (is(/^\/fee-structures\/\d+\/bill$/) || is(/^\/payroll\/run$/)) return { created: 0 };
  if (is(/^\/loans\/\d+\/return$/)) { const l = byId("loans", id)!, days_late = Math.max(0, Math.round((Date.parse(TODAY) - Date.parse(l.due_on)) / 864e5)); edit("loans", id, { returned_on: TODAY, fine: days_late * 5 }); return { days_late, fine: days_late * 5 }; }
  if (is(/^\/visitors\/\d+\/sign-out$/)) return edit("visitors", id, { departed_at: new Date().toISOString() });
  if (is(/^\/hostel-allocations\/\d+\/end$/)) return edit("hostel_allocations", id, { end_date: TODAY });
  if (is(/^\/students\/move$/)) { const leaving = ["transfer", "withdrawal", "graduation"].includes(b.kind); if (!leaving && !b.to_section_id) stop("Choose the new section.", 422); for (const s of b.student_ids) { const old = byId("students", s)!; add("student_movements", { student_id: s, kind: b.kind, from_section_id: old.section_id, to_section_id: leaving ? null : b.to_section_id, date: TODAY, note: b.note ?? null }); edit("students", s, leaving ? { status: { transfer: "transferred", withdrawal: "withdrawn", graduation: "graduated" }[b.kind as string] } : { section_id: b.to_section_id }); } return { moved: b.student_ids.length }; }
  if (is(/^\/registrations\/\d+\/(approve|reject)$/)) return edit("users", id, { status: parts[2] === "approve" ? "active" : "rejected", role: b.role });
  if (is(/^\/users\/\d+\/(disable|enable)$/)) return edit("users", id, { status: parts[2] === "disable" ? "disabled" : "active" });
  if (is(/^\/users\/\d+\/link$/)) return {};
  if (is(/^\/users\/\d+\/unlock$/)) { roll.set("unlocked", "1"); return {}; }
  if (is(/^\/inbox\/read$/)) { inbox = inbox.map((i) => ({ ...i, read: true })); return {}; }
  if (is(/^\/notifications\/send$/)) { const people = b.section_id ? inSection(b.section_id).length : ({ everyone: 5054, staff: 138, teachers: 126, parents: 2458, students: STUDENTS } as Record<string, number>)[b.audience]; add("notifications", { title: b.title, body: b.body, channel: b.channel, audience: b.audience, sent: people, failed: 0 }); return { people }; }
  return stop(NOT_HERE);
}

export async function demoServer(role: string, method: string, path: string, body: unknown): Promise<Response> {
  await new Promise((done) => setTimeout(done, 90)); // long enough for loading states to be seen, short enough not to annoy
  try {
    if (body instanceof FormData && /\/(photo|pictures)$/.test(path)) body = { picture: await dataUrl(body.get("file") as Blob) };
    const result = answer(role, method, new URL(path, "http://demo"), (body ?? {}) as Body);
    if (typeof result === "string") return new Response(result, { headers: { "content-type": "text/plain" } });
    return result === undefined ? new Response(null, { status: 204 }) : Response.json(result);
  } catch (e) {
    if (e instanceof Stop) return Response.json({ detail: e.message }, { status: e.status });
    console.error(e);
    return Response.json({ detail: "The demo had a problem with that request." }, { status: 400 });
  }
}
