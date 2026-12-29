/** A student's quizzes and results. */
import { ListChecks } from "lucide-react";
import { useState } from "react";
import { api, type Row } from "@/api";
import { Act, Empty, Hint, Line, Load, Modal, Panel, Rows, Status } from "@/app/kit";
import { Button } from "@/components/ui/button";
import { showTime, useRun } from "@/lib/core";
import { cn } from "@/lib/utils";
import { TakeQuiz } from "./TakeQuiz";
import type { Attempt, Q } from "./types";

const QUIZ: Record<string, [string, string]> = { open: ["pending", "Open"], started: ["pending", "Started"], soon: ["draft", "Not open yet"], missed: ["overdue", "Missed"], done: ["approved", "Done"] };
type Outcome = { title: string; score: number; out_of: number; closes_at: string; closed: boolean; questions: Q[] };

const QuizResult = ({ id }: { id: number }) => <Load<Outcome> path={`/quizzes/${id}/result`}>{(r) => <div className="grid gap-4"><p className="text-3xl font-semibold tabular-nums">{r.score} / {r.out_of}</p>
  {!r.closed && <Hint>{`The right answers appear after the quiz closes on ${showTime(r.closes_at)}.`}</Hint>}
  {r.questions.map((q, i) => <div key={q.id} className="rounded-xl border p-4"><p className="mb-2 font-medium" translate="no">{i + 1}. {q.question}</p><ul className="grid gap-1 text-sm">{Object.entries(q.options).map(([k, v]) => (
    <li key={k} className={cn("flex items-center gap-2", k === q.answer ? "font-semibold text-good" : k === q.chosen ? "text-bad" : "text-muted-foreground")}><span translate="no">{v}</span>{k === q.answer && <span>(right answer)</span>}{k === q.chosen && k !== q.answer && <span>(your answer)</span>}</li>))}</ul></div>)}</div>}</Load>;

export function MyQuizzes() {
  const run = useRun();
  const [taking, setTaking] = useState<Attempt | null>(null);
  const [result, setResult] = useState<Row | null>(null);
  if (taking) return <TakeQuiz quiz={taking} done={() => { setResult({ id: taking.id, title: taking.title }); setTaking(null); }} />;
  return <><Load<Row[]> path="/my-quizzes">{(rows) => !rows.length ? <Empty icon={ListChecks}>No quizzes yet.</Empty> : <Panel><Rows>{rows.map((q) => (
    <Line key={q.id} icon={ListChecks} main={<span translate="no">{q.title}</span>} sub={<><span translate="no">{q._labels?.subject_id}</span>{`, ${q.minutes} minutes`}<span className="block">{q.state === "soon" ? `Opens ${showTime(q.opens_at)}` : `Closes ${showTime(q.closes_at)}`}</span></>}>
      {q.state === "done" ? <Button size="sm" variant="outline" onClick={() => setResult(q)}>{q.score} / {q.out_of}</Button> : <Status value={QUIZ[q.state][0]}>{QUIZ[q.state][1]}</Status>}
      {(q.state === "open" || q.state === "started") && <Act size="sm" onClick={async () => { let a: Attempt | null = null; await run(async () => { a = await api.post<Attempt>(`/quizzes/${q.id}/start`); }); setTaking(a); }}>{q.state === "open" ? "Start" : "Carry on"}</Act>}</Line>))}</Rows></Panel>}</Load>
    {result && <Modal heading={result.title} onClose={() => setResult(null)}><QuizResult id={result.id} /></Modal>}</>;
}
