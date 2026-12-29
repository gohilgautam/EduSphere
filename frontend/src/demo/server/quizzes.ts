/** Quizzes and the question bank. */
import type { Row } from "@/api";
import { byId } from "@/demo/data";
import type { Body } from "./base";
import { dress, scope } from "./records";

export const chosenQuestions = new Map<string, number[]>([["quizzes1", [1, 2, 3, 4]], ["quizzes2", [6, 7]], ["quizzes3", [1, 3, 5]]]);
export const questionsOf = (kind: string, id: number) => (chosenQuestions.get(kind + id) ?? []).map((q) => byId("questions", q)!).filter(Boolean);
export const brief = (q: Row, answer = true) => ({ id: q.id, question: q.question, kind: q.kind, marks: q.marks, topic: q.topic, difficulty: q.difficulty, options: Object.fromEntries(["a", "b", "c", "d"].filter((k) => q[`option_${k}`]).map((k) => [k, q[`option_${k}`]])), ...(answer ? { answer: q.answer } : {}) });
export type Try = { answers: Record<string, string>; ends: number; done: boolean; score: number; out_of: number };
export const tries = new Map<number, Try>([[2, { answers: { 6: "c", 7: "a" }, ends: 0, done: true, score: 1, out_of: 2 }]]);
export const wrapUp = (id: number, x: Try) => { const q = questionsOf("quizzes", id); x.done = true; x.score = q.reduce((n, y) => n + (x.answers[y.id] === y.answer ? y.marks : 0), 0); x.out_of = q.reduce((n, y) => n + y.marks, 0); };
export const myQuizzes = () => scope("student", "quizzes").map((q) => { const x = tries.get(q.id), now = new Date().toISOString(); if (x && !x.done && Date.now() > x.ends) wrapUp(q.id, x); const own: Body = { state: x?.done ? "done" : x ? "started" : now < q.opens_at ? "soon" : now >= q.closes_at ? "missed" : "open", score: x?.done ? x.score : null, out_of: x?.out_of ?? null }; return Object.assign(dress("quizzes")(q), own) as Row; });
