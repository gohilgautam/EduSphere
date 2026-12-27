import { ArrowRight, BarChart3, Download } from "lucide-react";
import { Link } from "react-router-dom";
import { api } from "@/api";
import { Act, Empty, PageHeader } from "@/app/kit";
import { REPORTS } from "@/app/reports";
import { useCan, useRun } from "@/lib/core";

export default function Reports() {
  const can = useCan(), run = useRun();
  const mine = REPORTS.filter((r) => can(r.module));
  if (!mine.length) return <Empty icon={BarChart3}>Your role has no reports.</Empty>;
  return <><PageHeader icon={BarChart3} heading="Reports" about="Open a report, or download its records for a spreadsheet." />
    {[...new Set(mine.map((r) => r.group))].map((g) => <section key={g} className="mb-7"><h2 className="mb-3 font-semibold">{g}</h2>
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">{mine.filter((r) => r.group === g).map((r) => <article key={r.name} className="soft lift relative flex gap-4 rounded-xl border bg-card p-4">
        <span className="grid size-10 shrink-0 place-items-center rounded-lg bg-secondary text-link"><r.icon className="size-5" aria-hidden /></span>
        <div className="min-w-0 flex-1"><h3 className="font-semibold"><Link to={r.to} className="after:absolute after:inset-0 after:rounded-xl focus-visible:outline-none focus-visible:after:ring-3 focus-visible:after:ring-ring/50">{r.name}</Link></h3><p className="mt-0.5 text-sm text-muted-foreground">{r.about}</p>
          <div className="mt-3 flex items-center justify-between"><span className="inline-flex items-center gap-1 text-sm font-medium text-link">Open<ArrowRight className="size-4" aria-hidden /></span>
            {r.list && can(r.module, "export") && <Act size="sm" variant="outline" className="relative z-10" onClick={() => run(() => api.save("GET", `/r/${r.list}/export`, `${r.list}.csv`))}><Download />CSV</Act>}</div></div></article>)}</div></section>)}</>;
}
