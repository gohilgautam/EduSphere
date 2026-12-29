/** An exam paper, ready to print. */
import { ArrowLeft, Printer } from "lucide-react";
import { useNavigate, useParams } from "react-router-dom";
import type { Row } from "@/api";
import { Load, None } from "@/app/kit";
import { Button } from "@/components/ui/button";
import { showDate, useMeta } from "@/lib/core";
import type { Q } from "./types";

export function QuestionPaper() {
  const { id } = useParams(), { school } = useMeta(), go = useNavigate();
  return <><div className="no-print mb-5 flex justify-between"><Button variant="outline" onClick={() => go(-1)}><ArrowLeft />Back</Button><Button onClick={() => print()}><Printer />Print or save as PDF</Button></div>
    <Load<{ sheet: Row; chosen: Q[] }> path={`/papers/${id}/questions`}>{({ sheet, chosen }) => <article className="soft mx-auto max-w-3xl rounded-2xl border border-slate-200 bg-white p-6 text-slate-900 sm:p-10 print:border-0 print:p-0 print:shadow-none">
      <header className="mb-6 border-b-2 border-slate-900 pb-4 text-center"><p className="text-xl font-bold" translate="no">{school?.name}</p><h1 className="mt-1 text-lg font-semibold" translate="no">{sheet.title}</h1><p className="mt-2 flex justify-between text-sm"><span>Date: {showDate(sheet.date)}</span><span>Maximum marks: {sheet.max_marks}</span></p></header>
      {!chosen.length ? <None>No questions have been chosen for this paper.</None> : <ol className="grid gap-6">{chosen.map((q, i) => <li key={q.id} className="break-inside-avoid"><div className="flex justify-between gap-4"><p className="whitespace-pre-wrap"><b className="mr-2">{i + 1}.</b><span translate="no">{q.question}</span></p><span className="shrink-0">[{q.marks}]</span></div>
        {q.kind === "written" ? <div className="h-24" /> : <ol className="mt-2 ml-6 grid gap-1 sm:grid-cols-2">{Object.entries(q.options).map(([k, v]) => <li key={k} translate="no">({k}) {v}</li>)}</ol>}</li>)}</ol>}</article>}</Load></>;
}
