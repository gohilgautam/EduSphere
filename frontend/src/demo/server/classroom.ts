/** Answers requests for messages, meetings, consent, quizzes, planner, clubs and ID cards. */
import type { Row } from "@/api";
import { byId, CHILDREN, inSection, label, ME, replace, rows } from "@/demo/data";
import { chosen, ID, kids, stop, type Body } from "./base";
import { chats, contacts, markChatRead } from "./chat";
import { consentFor } from "./consent";
import { fakeCode } from "./idCard";
import { cover, covers, syllabus } from "./lessons";
import { planner } from "./planner";
import { todo } from "./portal";
import { brief, chosenQuestions, myQuizzes, questionsOf, tries, wrapUp, type Try } from "./quizzes";
import { add, dress, edit, scope } from "./records";
import { badges, support } from "./results";

export const NEXT = Symbol("not a classroom request");

export function classroom(role: string, method: string, path: string, p: URLSearchParams, b: Body): unknown {
  const [a, second, third, fourth] = path.slice(1).split("/"), id = Number(second), get = method === "GET", me = ID(role);
  if (a === "todo") return todo(role);
  if (a === "my") return (second === "students" ? kids(role).map((x) => ({ id: x, label: label("students", x) })) : rows("subjects").map((x) => ({ id: x.id, label: x.name }))).filter((x) => x.label.toLowerCase().includes((p.get("q") ?? "").toLowerCase()));
  if (a === "chat") {
    if (get && !second) return contacts(role);
    if (get) { markChatRead(id, me); return chats.filter((c) => (c.a === me && c.b === id) || (c.a === id && c.b === me)).map((c, i) => ({ id: i + 1, mine: c.a === me, body: c.body, at: c.at, read: c.read })); }
    if (second === "class") return { people: inSection(Number(third)).length * (b.to === "both" ? 2 : 1) };
    chats.push({ a: me, b: id, body: b.body, at: new Date().toISOString(), read: false }); return {};
  }
  if (a === "meetings") {
    if (second === "open") { const min = (v: string) => Number(v.slice(0, 2)) * 60 + Number(v.slice(3, 5)), hm = (v: number) => `${String(Math.floor(v / 60)).padStart(2, "0")}:${String(v % 60).padStart(2, "0")}:00`; let created = 0; for (let s = min(b.start_time); s + b.minutes <= min(b.end_time); s += b.minutes, created++) add("meeting_slots", { staff_id: b.staff_id ?? ME[role as keyof typeof ME], date: b.date, start_time: hm(s), end_time: hm(s + b.minutes), place: b.place ?? null, student_id: null, booked_by_id: null, topic: null }); return created ? { created } : stop("There isn't room for one meeting between those times.", 422); }
    return edit("meeting_slots", id, third === "book" ? { student_id: b.student_id, booked_by_id: me, topic: b.topic ?? null } : { student_id: null, booked_by_id: null, topic: null });
  }
  if (a === "consent") {
    if (get && !second) return consentFor();
    if (get) { const f = byId("consent_forms", id)!; return (f.section_id ? inSection(f.section_id) : scope(role, "students").slice(0, 200)).map((s) => { const r = rows("consent_replies").find((x) => x.form_id === id && x.student_id === s.id); return { id: s.id, name: s.full_name, number: s.admission_no, answer: r?.answer ?? null, signed_name: r?.signed_name ?? null }; }); }
    const old = rows("consent_replies").find((x) => x.form_id === id && x.student_id === b.student_id), next = { answer: b.answer, signed_name: b.signed_name, created_by_id: me };
    return old ? edit("consent_replies", old.id, next) : add("consent_replies", { form_id: id, student_id: b.student_id, ...next });
  }
  if (a === "complaints") return edit("complaints", id, { status: b.status, reply: b.reply ?? null });
  if (a === "doubts") return edit("doubts", id, { answer: b.answer, status: "answered", answered_by_id: me });
  if (a === "my-quizzes") return myQuizzes();
  if ((a === "quizzes" || a === "papers") && third === "questions") {
    if (!get) { chosenQuestions.set(a + id, b.ids); return {}; }
    const sheet = byId(a === "papers" ? "exam_papers" : "quizzes", id)!;
    return { sheet: dress(a === "papers" ? "exam_papers" : "quizzes")(sheet), chosen: questionsOf(a, id).map((q) => brief(q)), bank: rows("questions").filter((q) => q.subject_id === sheet.subject_id && (a === "papers" || q.kind === "multiple choice")).map((q) => brief(q)) };
  }
  if (a === "quizzes") {
    const quiz = byId("quizzes", id)!;
    if (third === "publish") return questionsOf(a, id).length ? edit("quizzes", id, { status: "published" }) : stop("Add at least one question first.", 422);
    if (third === "results") return inSection(quiz.section_id).map((s, i) => { const all = questionsOf(a, id).reduce((n, q) => n + q.marks, 0), mine = s.id === CHILDREN[0] ? tries.get(id) : undefined, took = s.id === CHILDREN[0] ? !!mine?.done : i % 4 !== 3; return { id: s.id, name: s.full_name, number: s.admission_no, state: took ? "done" : "not taken", score: took ? mine?.score ?? Math.max(1, all - (i % 3)) : null, out_of: took ? all : null }; });
    if (third === "start") { const x = tries.get(id) ?? { answers: {}, ends: Date.now() + quiz.minutes * 60_000, done: false, score: 0, out_of: 0 }; if (x.done) stop("You have already taken this quiz.", 409); tries.set(id, x); return { id, title: quiz.title, seconds_left: Math.max(0, Math.round((x.ends - Date.now()) / 1000)), answers: x.answers, questions: questionsOf(a, id).map((q) => brief(q, false)) }; }
    const x = tries.get(id) ?? stop("Start the quiz first.", 409) as never as Try;
    if (third === "answers") { x.answers = b.answers; if (b.finish) wrapUp(id, x); return { finished: x.done, score: x.score, out_of: x.out_of }; }
    const closed = new Date().toISOString() >= quiz.closes_at;
    return { title: quiz.title, score: x.score, out_of: x.out_of, closes_at: quiz.closes_at, closed, questions: closed ? questionsOf(a, id).map((q) => ({ ...brief(q), chosen: x.answers[q.id] ?? null })) : [] };
  }
  if (a === "assignments" && third === "copy") { const { id: _, ...old } = byId("assignments", id)!; return add("assignments", { ...old, section_id: b.section_id, due_at: b.due_at }); }
  if (a === "syllabus") return syllabus(role);
  if (a === "support") return support(role);
  if (a === "cover") { if (get) return cover(p.get("day")!); if (b.staff_id) covers.set(`${b.slot_id}${b.date}`, b.staff_id); else covers.delete(`${b.slot_id}${b.date}`); return {}; }
  if (a === "activities") {
    const student = CHILDREN[0], kinds = { clubs: ["club_members", "club_id"], events: ["event_signups", "event_id"] } as const;
    const view = (kind: "clubs" | "events") => (r: Row) => { const [list, key] = kinds[kind], in_ = rows(list).filter((x) => x[key] === r.id); return { ...dress(kind)(r), joined: in_.some((x) => x.student_id === student), members: in_.length, left: r.places ? Math.max(0, r.places - in_.length) : null }; };
    if (get) return { clubs: rows("clubs").map(view("clubs")), events: rows("events").filter((e) => e.signup && e.starts_at > new Date().toISOString()).map(view("events")) };
    const [list, key] = kinds[second as "clubs" | "events"], row = Number(third);
    if (fourth === "join") add(list, { [key]: row, student_id: student }); else replace(list, rows(list).filter((x) => !(x[key] === row && x.student_id === student)));
    return {};
  }
  if (a === "badges") return badges(id);
  if (a === "reservations") return edit("book_reservations", id, { status: "cancelled" });
  if (a === "planner") return planner();
  if (a === "id-card") { const s = byId("students", CHILDREN[0])!; return { name: s.full_name, number: s.admission_no, section: label("sections", s.section_id), date_of_birth: s.date_of_birth, blood_group: s.blood_group, status: s.status, photo: chosen.get(role) ?? null, qr: fakeCode() }; }
  return NEXT;
}
