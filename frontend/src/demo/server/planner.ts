/** The student planner. */
import type { Row } from "@/api";
import { day, iso, label, TODAY } from "@/demo/data";
import type { Body } from "./base";
import { portal } from "./portal";
import { myQuizzes } from "./quizzes";
import { scope } from "./records";

export function planner() {
  const next = day(1), out: Body[] = [];
  const put = (kind: string, r: Row, date: string, module: string, done: boolean, sub: string | null, remind?: string | null) => out.push({ kind, id: r.id, title: r.title, date, module, done, sub, remind: !done && (remind ? remind <= TODAY : date <= next) });
  for (const h of portal("student").children![0].homework as Row[]) put("homework", h, iso(new Date(h.due_at)), "homework", h.submitted, label("subjects", h.subject_id));
  for (const p of scope("student", "exam_papers")) if (p.date >= TODAY) put("exam", p, p.date, "examinations", false, label("subjects", p.subject_id));
  for (const q of myQuizzes()) if (q.closes_at > new Date().toISOString()) put("quiz", q, iso(new Date(q.closes_at)), "quizzes", q.state === "done", label("subjects", q.subject_id));
  for (const k of scope("student", "study_tasks")) if (!k.done || k.due_on >= TODAY) put("task", k, k.due_on, "planner", k.done, k.notes, k.remind_on);
  return out.sort((a, b) => a.date.localeCompare(b.date) || a.title.localeCompare(b.title));
}
