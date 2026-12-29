/** A student's homework, exams, quizzes and tasks by day. */
import { CalendarDays, Check, ClipboardList, FileText, ListChecks, type LucideIcon } from "lucide-react";
import { Link } from "react-router-dom";
import { api } from "@/api";
import { Empty, Line, Load, Panel, Rows, Status } from "@/app/kit";
import { Button } from "@/components/ui/button";
import { Checkbox } from "@/components/ui/checkbox";
import { showDate, useMeta, useRun } from "@/lib/core";
import { cn } from "@/lib/utils";

type Plan = { kind: string; id: number; title: string; date: string; sub: string | null; done: boolean; remind: boolean; module: string };
const PLAN: Record<string, [LucideIcon, string]> = { homework: [ClipboardList, "Homework"], exam: [FileText, "Exam"], quiz: [ListChecks, "Quiz"], task: [Check, "My task"] };

export function Planner() {
  const run = useRun(), { today } = useMeta();
  return <Load<Plan[]> path="/planner">{(items) => !items.length ? <Empty icon={CalendarDays}>Nothing is planned. Add your own tasks under Tasks.</Empty> : <div className="grid max-w-3xl gap-4">{[...new Set(items.map((i) => i.date))].map((d) => (
    <Panel key={d} heading={<span className={cn(d < today && "text-bad")}>{d === today ? "Today" : showDate(d)}</span>}><Rows>{items.filter((i) => i.date === d).map((i) => <Line key={`${i.kind}${i.id}`} icon={PLAN[i.kind][0]} main={<span className={cn(i.done && "line-through opacity-60")} translate="no">{i.title}</span>} sub={<>{PLAN[i.kind][1]}{i.sub && <span translate="no">, {i.sub}</span>}</>}>
      {i.remind && <Status value="pending">Reminder</Status>}{i.kind === "task" ? <Checkbox aria-label={`Done: ${i.title}`} checked={i.done} onCheckedChange={(v) => run(() => api.patch(`/r/study_tasks/${i.id}`, { done: !!v }))} /> : i.done ? <Status value="approved">Done</Status> : <Button size="sm" variant="outline" asChild><Link to={`/m/${i.module}`}>Open</Link></Button>}</Line>)}</Rows></Panel>))}</div>}</Load>;
}
