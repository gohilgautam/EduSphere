import { CalendarDays, ChevronLeft, ChevronRight, ClipboardList, FileText, Plus } from "lucide-react";
import { useState } from "react";
import { useSearchParams } from "react-router-dom";
import { api, type Row } from "@/api";
import { SmartForm, useEditable } from "@/app/form";
import { Empty, Line, Modal, None, PageHeader, Panel, Rows } from "@/app/kit";
import { Button } from "@/components/ui/button";
import { locale, t } from "@/i18n";
import { dayKey, showDate, showTime, useListInfo, useMeta, useRows, useRun } from "@/lib/core";
import { cn } from "@/lib/utils";

const KINDS = { event: { name: "Events", icon: CalendarDays, dot: "bg-chart-1" }, exam: { name: "Exams", icon: FileText, dot: "bg-chart-4" }, homework: { name: "Homework due", icon: ClipboardList, dot: "bg-chart-2" } } as const;
type Item = { id: string; kind: keyof typeof KINDS; day: string; name: string; sub: string };

function AddEvent({ day, onClose }: { day: string; onClose: () => void }) {
  const info = useListInfo("events")!;
  const run = useRun();
  const fields = useEditable(info.list).map((f) => (f.name === "starts_at" ? { ...f, default: new Date(`${day}T09:00`).toISOString() } : f));
  return <Modal heading="Add event" onClose={onClose}><SmartForm fields={fields} submit="Add event" onSubmit={async (v) => { if (await run(() => api.post("/r/events", v), "Event added")) onClose(); }} /></Modal>;
}

export default function Calendar() {
  const { today } = useMeta(), [params] = useSearchParams();
  const asked = /^\d{4}-\d{2}-\d{2}$/.test(params.get("day") ?? "") ? params.get("day")! : today;
  const events = useListInfo("events");
  const [month, setMonth] = useState(() => new Date(`${asked.slice(0, 7)}-01T00:00`));
  const [day, setDay] = useState(asked);
  const [adding, setAdding] = useState(false);
  const first = new Date(month); first.setDate(1 - ((month.getDay() + 6) % 7));
  const days = Array.from({ length: 42 }, (_, i) => new Date(first.getFullYear(), first.getMonth(), first.getDate() + i));
  const from = days[0].toISOString(), to = new Date(days[41].getTime() + 864e5).toISOString();
  const range = (f: string, dates = false) => ({ size: 200, [`${f}__from`]: dates ? dayKey(days[0]) : from, [`${f}__to`]: dates ? dayKey(days[41]) : to });
  const ev = useRows("events", range("starts_at")), papers = useRows("exam_papers", range("date", true)), work = useRows("assignments", range("due_at"));
  const make = (kind: Item["kind"], rows: Row[], at: (r: Row) => string, sub: (r: Row) => string) => rows.map((r): Item => ({ id: kind + r.id, kind, name: r.title, day: at(r), sub: sub(r) }));
  const items = [...make("event", ev.items, (r) => dayKey(new Date(r.starts_at)), (r) => [showTime(r.starts_at), r.location].filter(Boolean).join(", ")),
    ...make("exam", papers.items, (r) => r.date, (r) => (r.start_time ? r.start_time.slice(0, 5) : "Exam")), ...make("homework", work.items, (r) => dayKey(new Date(r.due_at)), (r) => `Due ${showTime(r.due_at)}`)];
  const kinds = ([["event", ev], ["exam", papers], ["homework", work]] as const).filter(([, r]) => r.allowed).map(([k]) => k);
  if (!kinds.length) return <Empty icon={CalendarDays}>Your role has no calendar.</Empty>;
  const canAdd = !!events?.module.actions.includes("create");
  const shift = (n: number) => setMonth(new Date(month.getFullYear(), month.getMonth() + n, 1));
  const chosen = items.filter((i) => i.day === day);
  return <>
    <PageHeader icon={CalendarDays} heading="Calendar" about="Events, exams and deadlines together.">{canAdd && <Button className="" onClick={() => setAdding(true)}><Plus />Add event</Button>}</PageHeader>
    <div className="grid items-start gap-5 xl:grid-cols-[1fr_340px]">
      <Panel>
        <div className="mb-4 flex flex-wrap items-center gap-2"><h2 className="mr-auto text-lg font-bold" aria-live="polite">{month.toLocaleDateString(locale(), { month: "long", year: "numeric" })}</h2>
          <Button variant="outline" onClick={() => { setMonth(new Date(`${today.slice(0, 7)}-01T00:00`)); setDay(today); }}>Today</Button><Button variant="outline" size="icon" aria-label="Previous month" onClick={() => shift(-1)}><ChevronLeft /></Button><Button variant="outline" size="icon" aria-label="Next month" onClick={() => shift(1)}><ChevronRight /></Button></div>
        <div className="grid grid-cols-7 text-center text-xs font-semibold text-muted-foreground">{days.slice(0, 7).map((d) => <span key={d.getDay()} className="pb-2">{d.toLocaleDateString(locale(), { weekday: "short" })}</span>)}</div>
        <div className="grid grid-cols-7 gap-1">{days.map((d) => {
          const key = dayKey(d), list = items.filter((i) => i.day === key), out = d.getMonth() !== month.getMonth();
          return <button key={key} type="button" aria-pressed={key === day} aria-label={`${d.toLocaleDateString(locale(), { day: "numeric", month: "long" })}, ${list.length} ${t("Events")}`} onClick={() => setDay(key)}
            className={cn("flex min-h-14 min-w-0 flex-col gap-1 rounded-xl border border-transparent p-1.5 text-left transition-colors hover:bg-accent focus-visible:ring-3 focus-visible:ring-ring/50 focus-visible:outline-none md:min-h-24", out && "opacity-45", key === day && "border-primary bg-accent")}>
            <span className={cn("grid size-7 place-items-center rounded-full text-sm font-semibold", key === today && "bg-primary text-white")}>{d.getDate()}</span>
            <span className="flex gap-1 md:hidden">{list.slice(0, 3).map((i) => <i key={i.id} className={cn("size-1.5 rounded-full", KINDS[i.kind].dot)} />)}</span>
            <span className="hidden w-full min-w-0 grid-cols-1 gap-1 md:grid">{list.slice(0, 2).map((i) => <span key={i.id} className="flex min-w-0 items-center gap-1.5 text-xs"><i className={cn("size-1.5 shrink-0 rounded-full", KINDS[i.kind].dot)} /><span className="truncate">{i.name}</span></span>)}{list.length > 2 && <span className="text-xs text-muted-foreground">{`${list.length - 2} more`}</span>}</span></button>;
        })}</div>
        <ul className="mt-4 flex flex-wrap gap-4 text-sm">{kinds.map((k) => <li key={k} className="flex items-center gap-2"><i className={cn("size-2.5 rounded-full", KINDS[k].dot)} />{KINDS[k].name}</li>)}</ul>
      </Panel>
      <Panel heading={showDate(day)}>{chosen.length ? <Rows>{chosen.map((i) => <Line key={i.id} icon={KINDS[i.kind].icon} main={i.name} sub={i.sub} />)}</Rows> : <None>Nothing on this day.</None>}</Panel>
    </div>
    {adding && <AddEvent day={day} onClose={() => setAdding(false)} />}
  </>;
}
