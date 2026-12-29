/** One student's marks across exams. */
import { ArrowLeft, TrendingDown, TrendingUp } from "lucide-react";
import { useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { Name } from "@/app/bits";
import { Trend } from "@/app/charts";
import { Choice } from "@/app/form";
import { Empty, Load, Records } from "@/app/kit";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";

type Card = { student: { id: number; name: string; section: string | null }; exams: { id: number; name: string; percent: number; subjects: { subject: string; marks: number | null; max: number }[] }[] };

export function Progress() {
  const { id } = useParams(), go = useNavigate();
  const [subject, setSubject] = useState("");
  return <><Button variant="outline" className="mb-5" onClick={() => go(-1)}><ArrowLeft />Back</Button><Load<Card> path={`/report-card/${id}`}>{(d) => {
    const exams = [...d.exams].reverse(), names = [...new Set(exams.flatMap((e) => e.subjects.map((s) => s.subject)))].sort();
    const mark = (e: Card["exams"][0], s: string) => { const x = e.subjects.find((y) => y.subject === s); return !x || x.marks === null ? null : Math.round((100 * x.marks) / x.max); };
    const rows = names.map((s) => { const seen = exams.map((e) => mark(e, s)).filter((v) => v !== null); return { s, first: seen[0] ?? null, last: seen.at(-1) ?? null, change: seen.length > 1 ? seen.at(-1)! - seen[0] : null }; });
    const points = exams.map((e) => ({ exam: e.name, percent: subject ? mark(e, subject) : Math.round(e.percent) })).filter((p): p is { exam: string; percent: number } => p.percent !== null);
    return <div className="grid gap-5"><header><h1 className="text-xl font-semibold sm:text-2xl" translate="no">{d.student.name}</h1><p className="text-sm text-muted-foreground" translate="no">{d.student.section}</p></header>
      {!exams.length ? <Empty icon={TrendingUp}>Progress appears here after the first results are published.</Empty> : <>
        <Trend heading="Marks across exams" about={subject ? undefined : "All subjects together"} x="exam" dataKey="percent" name="Marks" domain={[0, 100]} format={(v) => `${v}%`} data={points} tools={<Choice className="w-44" label="Subject" empty="All subjects" value={subject} options={names} names={Object.fromEntries(names.map((n) => [n, n]))} onChange={setSubject} />} />
        <Records rows={rows} keyOf={(r) => r.s} columns={[{ label: "Subject", cell: (r) => <Name>{r.s}</Name> }, { label: "First exam", num: true, cell: (r) => r.first === null ? "–" : `${r.first}%` }, { label: "Latest exam", num: true, cell: (r) => r.last === null ? "–" : `${r.last}%` },
          { label: "Change", num: true, cell: (r) => r.change === null ? "–" : <span className={cn("inline-flex items-center gap-1", r.change > 0 ? "text-good" : r.change < 0 && "text-bad")}>{r.change > 0 ? <TrendingUp className="size-4" aria-hidden /> : r.change < 0 && <TrendingDown className="size-4" aria-hidden />}{r.change > 0 && "+"}{r.change}</span> }]} /></>}</div>; }}</Load></>;
}
