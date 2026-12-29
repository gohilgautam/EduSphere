/** Taking a timed quiz. */
import { Clock } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { api } from "@/api";
import { Act } from "@/app/kit";
import { useRun } from "@/lib/core";
import { cn } from "@/lib/utils";
import type { Attempt } from "./types";

export function TakeQuiz({ quiz, done }: { quiz: Attempt; done: () => void }) {
  const run = useRun();
  const [answers, setAnswers] = useState(quiz.answers);
  const [end] = useState(() => Date.now() + quiz.seconds_left * 1000);
  const [left, setLeft] = useState(quiz.seconds_left);
  const [saved, setSaved] = useState(true);
  const now = useRef(answers), over = useRef(false), queue = useRef<Promise<unknown>>(Promise.resolve());
  const finish = async () => {
    if (over.current) return;
    over.current = true;
    await queue.current;
    if (await run(() => api.put(`/quizzes/${quiz.id}/answers`, { answers: now.current, finish: true }), "Quiz handed in")) done(); else over.current = false;
  };
  useEffect(() => { const timer = setInterval(() => { const s = Math.max(0, Math.ceil((end - Date.now()) / 1000)); setLeft(s); if (!s) { clearInterval(timer); void finish(); } }, 500); return () => clearInterval(timer); }, []);
  // Each choice is saved in turn, so closing the page doesn't lose work.
  const choose = (id: number, key: string) => {
    const next = { ...now.current, [id]: key };
    now.current = next; setAnswers(next);
    queue.current = queue.current.then(() => over.current ? null : api.put(`/quizzes/${quiz.id}/answers`, { answers: now.current }).then(() => setSaved(true), () => setSaved(false)));
  };
  const count = Object.keys(answers).length;
  return <div className="mx-auto max-w-3xl">
    <div className="sticky top-16 z-10 mb-5 flex flex-wrap items-center gap-3 rounded-2xl border bg-card p-4 shadow-sm"><h2 className="flex-1 font-semibold" translate="no">{quiz.title}</h2><span className="text-sm text-muted-foreground">{`${count} of ${quiz.questions.length} answered`}</span>
      <span role="timer" className={cn("flex items-center gap-2 font-semibold tabular-nums", left < 60 && "text-bad")}><Clock className="size-4" aria-hidden />{Math.floor(left / 60)}:{String(left % 60).padStart(2, "0")}</span></div>
    {!saved && <p role="alert" className="mb-4 rounded-xl bg-amber-500/15 p-3 text-sm text-warn">Your last answer hasn't been saved. Check your connection.</p>}
    <ol className="grid gap-4">{quiz.questions.map((q, i) => <li key={q.id}><fieldset className="soft rounded-2xl border bg-card p-5"><legend className="sr-only">{`Question ${i + 1}`}</legend>
      <p className="mb-3 font-medium"><span className="mr-2 text-muted-foreground">{i + 1}.</span><span className="whitespace-pre-wrap" translate="no">{q.question}</span></p>
      <div className="grid gap-2">{Object.entries(q.options).map(([k, v]) => <label key={k} className={cn("flex cursor-pointer items-center gap-3 rounded-xl border p-3 has-focus-visible:ring-3 has-focus-visible:ring-ring/50", answers[q.id] === k ? "border-primary bg-secondary" : "hover:bg-muted")}>
        <input type="radio" name={`q${q.id}`} className="accent-primary" checked={answers[q.id] === k} onChange={() => choose(q.id, k)} /><span translate="no">{v}</span></label>)}</div></fieldset></li>)}</ol>
    <div className="mt-5 flex justify-end"><Act onClick={finish}>Hand in quiz</Act></div></div>;
}
