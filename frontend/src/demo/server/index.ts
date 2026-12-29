/** Answers the same requests as the FastAPI server, using the fictional records in data.ts. Nothing leaves the browser. */
import type { Row } from "@/api";
import { byId, CHILDREN, day, inSection, label, ME, replace, rows, SCHOOL, STUDENTS, TODAY } from "@/demo/data";
import source from "@/demo/meta.json";
import { chosen, dataUrl, fields, ID, NOT_HERE, perms, person, portrait, roles, stop, Stop, type Body } from "./base";
import { waitingChats } from "./chat";
import { classroom, NEXT } from "./classroom";
import { dashboard, registrations } from "./dashboard";
import { messages, markInboxRead } from "./inbox";
import { owed, statement } from "./money";
import { portal } from "./portal";
import { print } from "./print";
import { add, csv, dress, edit, list } from "./records";
import { card, markOf, marksIn, roll, statusOf } from "./results";

function answer(role: string, method: string, url: URL, b: Body): unknown {
  const path = url.pathname, p = url.searchParams, parts = path.slice(1).split("/"), id = Number(parts[1]);
  const is = (pattern: RegExp, m = "POST") => method === m && pattern.test(path);
  const shared = parts[0] === "r" ? NEXT : classroom(role, method, path, p, b);
  if (shared !== NEXT) return shared;
  if (parts[0] === "r") {
    const key = parts[1], row = Number(parts[2]);
    if (method === "GET") {
      if (parts[2] === "options") return list(role, key, p).slice(0, 30).map((r) => ({ id: r.id, label: label(key, r.id) }));
      if (parts[2] === "export") return csv(key, list(role, key, p));
      const found = list(role, key, p), size = Number(p.get("size") ?? 25), page = Number(p.get("page") ?? 1);
      return { total: found.length, items: found.slice((page - 1) * size, page * size).map(dress(key)) };
    }
    if (parts[2] === "import") stop(NOT_HERE);
    if (parts[3] === "approve" || parts[3] === "reject") return edit(key, row, { status: parts[3] === "approve" && key === "certificate_requests" ? "issued" : `${parts[3]}${parts[3] === "approve" ? "d" : "ed"}` });
    if (method === "POST") {
      const defaults = Object.fromEntries(fields[key].map((f) => [f.name, f.default ?? null]));
      if (key === "announcements" && !b.publish_on) b = { ...b, publish_on: TODAY };
      const has = (f: string) => fields[key].some((x) => x.name === f), child = byId("students", CHILDREN[0])!;
      if (key === "book_reservations") { const out = rows("loans").filter((l) => l.book_id === b.book_id && !l.returned_on).length; if (out < byId("books", b.book_id)!.copies) stop("A copy is on the shelf, so there is no need to reserve it.", 409); }
      return add(key, { ...defaults, ...(has("created_by_id") ? { created_by_id: ID(role) } : {}), ...(role === "student" && has("student_id") ? { student_id: child.id } : {}), ...(key === "doubts" ? { section_id: child.section_id } : {}), ...(key === "achievements" && !b.awarded_on ? { awarded_on: TODAY } : {}), ...b, ...(key === "leave_requests" && role !== "school_admin" ? { staff_id: ME[role as keyof typeof ME] } : {}) });
    }
    if (method === "PATCH") return edit(key, row, b);
    if (method === "DELETE") return void replace(key, rows(key).filter((r) => r.id !== row));
  }
  if (method === "GET") switch (parts[0]) {
    case "meta": {
      const mine = roles[role], modules = source.modules.filter((m) => mine[m.key]).map((m) => ({ ...m, actions: mine[m.key].a, lists: m.lists.filter((l) => l.key in mine[m.key].l).map((l) => ({ ...l, write: mine[m.key].l[l.key] })) }));
      const photo = chosen.has(role) ? chosen.get(role) : portrait(ME[role as keyof typeof ME]);
      return { user: { ...person(role), role, photo }, school: SCHOOL, schools: role === "super_admin" ? rows("schools").map((s) => ({ id: s.id, name: s.name })) : [], modules, today: TODAY, channels: { in_app: true, email: true, sms: false, whatsapp: false }, online_payments: false, unread: messages(role).filter((i) => !i.read).length, unread_chats: waitingChats(role) };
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
      return people.map((x) => ({ id: x.id, name: x.full_name, number: x.admission_no ?? x.employee_no, status: statusOf(kind, x.id, date), note: null, on_leave: kind === "student" && rows("student_leaves").some((l) => l.student_id === x.id && l.status === "approved" && l.start_date <= date && l.end_date >= date) }));
    }
    case "papers": { const paper = byId("exam_papers", id)!; return { paper: dress("exam_papers")(paper), students: inSection(paper.section_id).map((s) => ({ id: s.id, name: s.full_name, number: s.admission_no, ...markOf(paper, s.id) })) }; }
    case "auth": { const me = person(role); return { can_edit: ["school_admin", "super_admin"].includes(role), school: SCHOOL.name, member_since: `${day(-420)}T09:00:00Z`, last_login_at: new Date().toISOString(), username: me.username, full_name: me.name, email: `${me.username}@greenfield.example`, phone: null, email_verified: true, phone_verified: false, channels: { in_app: true, email: true, sms: false, whatsapp: false }, sessions: [{ id: 1, device: navigator.userAgent, ip: "10.0.0.12", last_seen_at: new Date().toISOString(), created_at: new Date().toISOString(), current: true }, { id: 2, device: "iPhone Safari/", ip: "10.0.0.31", last_seen_at: new Date(Date.now() - 26 * 3600_000).toISOString(), created_at: new Date().toISOString(), current: false }] }; }
    case "users": { const u = byId("users", id)!, kind = ["parent", "student"].includes(u.role) ? "students" : "staff", q = (p.get("q") ?? "").toLowerCase(); return rows(kind).map((r) => ({ id: r.id, label: label(kind, r.id) })).filter((r) => r.label.toLowerCase().includes(q)).slice(0, 30); }
    case "register": {
      const kind = parts[1], q = (p.get("q") ?? "").toLowerCase(), key = ({ children: "students", "class-teacher": "sections" } as Record<string, string>)[kind] ?? kind;
      const free = (r: Row) => kind === "class-teacher" ? !r.class_teacher_id : kind === "hostels" ? !r.warden_id : kind === "students" || kind === "staff" ? !r.user_id && r.status === "active" : true;
      return rows(key).filter(free).map((r) => ({ id: r.id, label: label(key, r.id) })).filter((r) => r.label.toLowerCase().includes(q)).slice(0, 50);
    }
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
  if (is(/^\/register$/)) {
    if (rows("users").some((u) => u.username === b.username.toLowerCase())) stop("That username is taken.", 409);
    const key = b.role === "student" ? "students" : "staff", known = b.record_id ? byId(key, b.record_id) : undefined;
    const u = add("users", { branch_id: null, username: b.username.toLowerCase(), full_name: b.full_name ?? known?.full_name, role: b.role, email: b.email ?? null, phone: b.phone ?? null, status: "active", email_verified_at: null, phone_verified_at: null, last_login_at: null, locked_until: null, failed_attempts: 0 });
    const who = { full_name: u.full_name, phone: u.phone, user_id: u.id, branch_id: null, status: "active" };
    if (known) edit(key, known.id, { user_id: u.id });
    else if (b.role === "student") add("students", { ...who, admission_no: b.admission_no, section_id: b.section_id, date_of_birth: b.date_of_birth ?? null, gender: b.gender ?? null, blood_group: b.blood_group ?? null, address: b.address ?? null, admitted_on: b.admitted_on ?? TODAY });
    else if (b.role === "parent") add("guardians", { student_id: b.student_id, name: u.full_name, relationship: b.relationship, phone: u.phone, email: u.email, user_id: u.id });
    else if (b.role !== "school_admin") { const s = add("staff", { ...who, email: u.email, employee_no: b.employee_no, position: b.position, department: b.department ?? null, joined_on: b.joined_on ?? TODAY }); if (b.class_section_id) edit("sections", b.class_section_id, { class_teacher_id: s.id }); }
    if (b.hostel_id) edit("hostels", b.hostel_id, { warden_id: u.id });
    return { id: u.id, username: u.username, role: u.role };
  }
  if (is(/^\/users\/\d+\/unlock$/)) { roll.set("unlocked", "1"); return {}; }
  if (is(/^\/inbox\/read$/)) { markInboxRead(); return {}; }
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
