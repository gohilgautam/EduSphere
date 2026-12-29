/** Home pages for teachers, parents and students, and what is waiting for them. */
import type { Row } from "@/api";
import { byId, inSection, label, ME, rows, TODAY, weekday } from "@/demo/data";
import { kids, mySections } from "./base";
import { waitingChats } from "./chat";
import { consentFor } from "./consent";
import { planner } from "./planner";
import { myQuizzes } from "./quizzes";
import { dress, scope } from "./records";
import { card, roll } from "./results";

export function portal(role: string) {
  const now = weekday(TODAY), slots = (test: (r: Row) => boolean) => rows("timetable_slots").filter((s) => s.weekday === now && test(s)).sort((a, b) => a.start_time.localeCompare(b.start_time)).map(dress("timetable_slots"));
  if (role === "teacher") return {
    day: now, today: slots((s) => s.staff_id === ME.teacher), papers: scope(role, "exam_papers").filter((p) => p.status === "draft" && p.date <= TODAY).map(dress("exam_papers")),
    to_grade: scope(role, "submissions").filter((s) => s.marks === null).map(dress("submissions")), sections: mySections().map((id, i) => ({ id, name: label("sections", id), marked: i % 3 !== 2 || roll.has(`student${inSection(id)[0]?.id}${TODAY}`) })) };
  return { day: now, children: kids(role).map((id) => { const s = byId("students", id)!; return { id, ...card(id), today: slots((x) => x.section_id === s.section_id),
    homework: rows("assignments").filter((a) => a.section_id === s.section_id && a.due_at > new Date().toISOString()).map((a) => ({ ...dress("assignments")(a), submitted: rows("submissions").some((x) => x.assignment_id === a.id && x.student_id === id) })),
    invoices: rows("invoices").filter((i) => i.student_id === id && i.status !== "paid").map(dress("invoices")) }; }) };
}

export function todo(role: string) {
  const n = (key: string, test: (r: Row) => boolean) => scope(role, key).filter(test).length, line = (module: string, count: number, text: string, tab: string | null = null) => ({ module, count, text, tab });
  const all = role === "teacher" ? [line("messages", waitingChats(role), "unread messages"), line("meetings", n("meeting_slots", (s) => !!s.student_id), "meetings booked"), line("student_leave", n("student_leaves", (l) => l.status === "pending"), "student leave requests to decide"), line("doubts", n("doubts", (d) => d.status === "open"), "student questions to answer")]
    : role === "parent" ? [line("messages", waitingChats(role), "unread messages"), line("meetings", n("meeting_slots", (s) => !!s.student_id), "meetings booked"), line("consent", consentFor().filter((f) => f.open && !f.answer).length, "forms to sign")]
    : role === "student" ? [line("messages", waitingChats(role), "unread messages"), line("quizzes", myQuizzes().filter((q) => ["open", "started"].includes(q.state)).length, "quizzes to take"), line("planner", planner().filter((i) => i.remind && i.kind !== "quiz").length, "due soon in your planner"), line("library", n("book_reservations", (r) => r.status === "ready"), "reserved books to collect", "book_reservations")] : [];
  return all.filter((x) => x.count);
}
