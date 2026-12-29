/** Attendance, marks, report cards and badges. */
import type { Row } from "@/api";
import { attendance, byId, label, rows, schoolDays, score } from "@/demo/data";
import { stop, type Body } from "./base";
import { scope } from "./records";

const grade = (p: number) => rows("grade_bands").find((b) => p >= b.min_percent)?.grade ?? "F";
export const roll = new Map<string, string>();
export const statusOf = (kind: string, id: number, date: string): string | null => roll.get(`${kind}${id}${date}`) ?? (kind === "student" ? attendance(id, date) : rows(kind === "staff" ? "staff_attendance" : "hostel_attendance").find((r) => (r.staff_id ?? r.student_id) === id && r.date === date)?.status ?? null);
export const marksIn = new Map<string, Body>();
export const markOf = (paper: Row, student: number): Body => marksIn.get(`${paper.id}-${student}`) ?? { marks: paper.status === "draft" ? null : score(student, paper.subject_id, paper.exam_id), absent: false, remark: null };

export function card(id: number) {
  const s = byId("students", id) ?? stop("Not found.", 404), days = schoolDays(60).map((d) => statusOf("student", id, d));
  const count = (x: string) => days.filter((d) => d === x).length, present = count("present"), late = count("late");
  const exams = rows("exams").map((e) => {
    const subjects = rows("exam_papers").filter((p) => p.exam_id === e.id && p.section_id === s.section_id && p.status === "published").reverse().map((p) => { const m = markOf(p, id); return { subject: label("subjects", p.subject_id), marks: m.marks, max: p.max_marks, absent: m.absent, grade: grade(m.marks ?? 0), passed: (m.marks ?? 0) >= p.pass_marks, remark: m.remark }; });
    const total = subjects.reduce((t, x) => t + (x.marks ?? 0), 0), out_of = subjects.length * 100, percent = out_of ? Math.round((1000 * total) / out_of) / 10 : 0;
    return { id: e.id, name: e.name, subjects, total, out_of, percent, grade: grade(percent), passed: subjects.every((x) => x.passed), remarks: rows("report_remarks").filter((r) => r.exam_id === e.id && r.student_id === id).map((r) => ({ by: byId("users", r.created_by_id)!.full_name, text: r.remark })) };
  }).filter((e) => e.subjects.length);
  return { student: { id, name: s.full_name, number: s.admission_no, section: label("sections", s.section_id) }, attendance: { absent: count("absent"), late, present, days: days.length, percent: Math.round((1000 * (present + late)) / days.length) / 10 }, exams };
}

export function badges(id: number) {
  const c = card(id), out: Body[] = rows("achievements").filter((a) => a.student_id === id).map((a) => ({ title: a.title, kind: a.kind, about: a.reason, on: a.awarded_on }));
  if (c.exams[0] && c.exams[0].percent >= 80) out.push({ title: "High achiever", kind: "academics", about: "Average marks of 80% or more", on: null });
  if (rows("club_members").some((m) => m.student_id === id)) out.push({ title: "Team player", kind: "activities", about: "Joined a school club", on: null });
  return out;
}

export function support(role: string) {
  return scope(role, "students").slice(0, 400).map((s) => { const c = card(s.id), marks = c.exams[0]?.percent ?? null; return { id: s.id, name: s.full_name, number: s.admission_no, section: label("sections", s.section_id), attendance: c.attendance.percent, marks, low_attendance: c.attendance.percent < 75, low_marks: marks !== null && marks < 40 }; }).filter((r) => r.low_attendance || r.low_marks);
}
