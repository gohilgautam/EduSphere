/** Reading and changing the fictional records. */
import type { Row } from "@/api";
import { byId, iso, label, ME, replace, rows, TODAY } from "@/demo/data";
import { fields, kids, mySections, person, portrait, stop, type Body } from "./base";

/** Keep each role to the records it may see, as the real server does. */
export function scope(role: string, key: string): Row[] {
  const all = rows(key);
  if (["school_admin", "principal", "vice_principal", "super_admin"].includes(role) || !all.length) return all;
  const has = (f: string) => fields[key]?.some((x) => x.name === f);
  if (role === "parent" || role === "student") {
    const mine = kids(role), sections = mine.map((id) => byId("students", id)!.section_id);
    if (key === "complaints") return all.filter((r) => r.created_by_id === person(role).id);
    if (key === "behavior_notes") return all.filter((r) => mine.includes(r.student_id) && r.shared);
    if (key === "consent_forms") return all.filter((r) => !r.section_id || sections.includes(r.section_id));
    if (key === "quizzes") return all.filter((r) => r.status === "published" && sections.includes(r.section_id));
    if (key === "meeting_slots") return all.filter((r) => mine.includes(r.student_id) || (!r.student_id && r.date >= TODAY));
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
    if (key === "consent_forms") return all.filter((r) => !r.section_id || mine.has(r.section_id));
    if (key === "meeting_slots") return all.filter((r) => r.staff_id === me);
    if (key === "questions") return all.filter((r) => r.subject_id === 2);
    if (key === "quizzes" || key === "lesson_plans" || key === "doubts") return all.filter((r) => mine.has(r.section_id) && r.subject_id === 2);
    if (key === "timetable_slots" || key === "teaching_assignments") return all.filter((r) => r.staff_id === me);
    if (key === "exam_papers" || key === "assignments") return all.filter((r) => mine.has(r.section_id) && r.subject_id === 2);
    if (key === "submissions") { const a = new Set(scope(role, "assignments").map((x) => x.id)); return all.filter((r) => a.has(r.assignment_id)); }
    if (has("section_id")) return all.filter((r) => mine.has(r.section_id));
    if (has("student_id")) return all.filter((r) => mine.has(byId("students", r.student_id)?.section_id));
  }
  if (role === "hostel_warden" && (key === "students" || key === "guardians")) { const live = new Set(rows("hostel_allocations").map((a) => a.student_id)); return all.filter((r) => live.has(key === "students" ? r.id : r.student_id)); }
  return all;
}

export const dress = (key: string) => (r: Row): Row => {
  const _labels: Record<string, string> = {};
  for (const f of fields[key] ?? []) if (f.ref && r[f.name]) _labels[f.name] = f.ref === "files" ? "Attachment" : label(f.ref, r[f.name]);
  const _photo = key === "staff" ? portrait(r.id) : key === "users" && r.id <= 138 ? portrait(r.id) : undefined;
  return { ...r, _labels, ...(_photo ? { _photo } : {}) };
};

/** A date with a time. Looking only for a "T" would also match "Tuesday". */
const STAMP = /^\d{4}-\d\d-\d\dT/;
const RESERVED = new Set(["q", "sort", "page", "size"]);

export function list(role: string, key: string, p: URLSearchParams) {
  if (!fields[key]) stop("Not found.", 404);
  let found = scope(role, key);
  for (const [name, value] of p) {
    if (RESERVED.has(name) || !value) continue;
    const [f, op] = name.split("__"), date = fields[key].find((x) => x.name === f)?.type === "date" || value.length === 10;
    const read = (r: Row) => { const v = r[f]; return typeof v === "string" && STAMP.test(v) && date ? iso(new Date(v)) : v; };
    const want = !date && STAMP.test(value) ? new Date(value).toISOString() : value;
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

export const add = (key: string, r: Body): Row => { const all = rows(key), row = { school_id: 1, created_at: new Date().toISOString(), ...r, id: Math.max(0, ...all.slice(0, 1).map((x) => x.id), all.length, ...all.slice(-1).map((x) => x.id)) + 1 } as Row; replace(key, [row, ...all]); return row; };
export const edit = (key: string, id: number, change: Body): Row => { const old = byId(key, id) ?? stop("Not found.", 404); const next = { ...(old as Row), ...change }; replace(key, rows(key).map((r) => (r.id === id ? next : r))); return next; };
export const csv = (key: string, found: Row[]) => { const f = fields[key], cell = (v: unknown) => { const s = v === null || v === undefined ? "" : String(v); return /[",\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s; }; return [f.map((x) => x.name).join(","), ...found.map((r) => f.map((x) => cell(x.ref ? label(x.ref, r[x.name]) : r[x.name])).join(","))].join("\n"); };
