/** Screens shared by teachers, parents and students: messages, meetings, consent, quizzes, cover, planner, clubs, badges and ID cards. */
import { ListChecks, Printer } from "lucide-react";
import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { api, type Row } from "@/api";
import { Act, Empty, Load } from "@/app/kit";
import { Checkbox } from "@/components/ui/checkbox";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { title, useRun } from "@/lib/core";
import { cn } from "@/lib/utils";
import type { Q } from "./types";

/** Choose questions from the bank for a quiz or a printed paper. */
export function ChooseQuestions({ kind, id, done }: { kind: "quizzes" | "papers"; id: number; done: () => void }) {
  return <Load<{ sheet: Row; chosen: Q[]; bank: Q[] }> path={`/${kind}/${id}/questions`}>{(d) => <Chooser key={d.chosen.map((q) => q.id).join()} kind={kind} d={d} done={done} />}</Load>;
}

function Chooser({ kind, d, done }: { kind: "quizzes" | "papers"; d: { sheet: Row; chosen: Q[]; bank: Q[] }; done: () => void }) {
  const run = useRun(), go = useNavigate();
  const [ids, setIds] = useState(d.chosen.map((q) => q.id));
  const [q, setQ] = useState("");
  const all = [...d.chosen, ...d.bank.filter((b) => !d.chosen.some((c) => c.id === b.id))];
  const marks = all.filter((x) => ids.includes(x.id)).reduce((n, x) => n + x.marks, 0);
  const open = kind === "papers" || d.sheet.status === "draft";
  const save = () => run(() => api.put(`/${kind}/${d.sheet.id}/questions`, { ids }), "Questions saved");
  if (!all.length) return <Empty icon={ListChecks}>There are no questions for this subject yet. Add some under Quizzes and question bank.</Empty>;
  return <div className="grid gap-4"><div className="flex flex-wrap items-center gap-3"><Input type="search" className="sm:w-64" aria-label="Find a question" placeholder="Find a question" value={q} onChange={(e) => setQ(e.target.value)} />
    <span className="text-sm text-muted-foreground">{`${ids.length} chosen, ${marks} marks`}{kind === "papers" && <span className={cn(marks !== d.sheet.max_marks && "text-warn")}>{` (paper has ${d.sheet.max_marks})`}</span>}</span></div>
    <ul className="grid max-h-[50dvh] gap-1 overflow-y-auto">{all.filter((x) => `${x.question} ${x.topic ?? ""}`.toLowerCase().includes(q.toLowerCase())).map((x) => <li key={x.id}><Label className="flex items-start gap-3 rounded-lg p-3 font-normal hover:bg-muted">
      <Checkbox disabled={!open} checked={ids.includes(x.id)} onCheckedChange={() => setIds(ids.includes(x.id) ? ids.filter((i) => i !== x.id) : [...ids, x.id])} /><span className="min-w-0 flex-1"><span className="block break-words" translate="no">{x.question}</span><span className="text-xs text-muted-foreground">{title(x.difficulty)}, {`${x.marks} marks`}{x.topic && <span translate="no">, {x.topic}</span>}</span></span></Label></li>)}</ul>
    {open && <footer className="flex flex-wrap justify-end gap-2">{kind === "papers" && <Act variant="outline" onClick={async () => { if (await save()) go(`/question-paper/${d.sheet.id}`); }}><Printer />Save and print</Act>}<Act onClick={async () => { if (await save()) done(); }}>Save questions</Act></footer>}</div>;
}
