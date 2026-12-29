/** A week of lessons. */
import { useState } from "react";
import { query, type Row } from "@/api";
import { Bar, Pick } from "@/app/bits";
import { Picker } from "@/app/form";
import { Empty, Load, None } from "@/app/kit";
import { useMeta } from "@/lib/core";
import { cn } from "@/lib/utils";

const DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"];
const HUES = ["border-l-chart-1", "border-l-chart-2", "border-l-chart-3", "border-l-chart-4"];

export const Slot = ({ slot: s }: { slot: Row }) => (
  <div className={cn("rounded-xl border border-l-4 bg-card p-3", HUES[s.subject_id % 4])}><div className="flex flex-wrap justify-between gap-x-3"><b>{s._labels?.subject_id}</b><span className="text-sm tabular-nums text-muted-foreground">{s.start_time.slice(0, 5)}–{s.end_time.slice(0, 5)}</span></div>
    <p className="text-sm text-muted-foreground">{[s._labels?.section_id, s._labels?.room_id].filter(Boolean).join(", ")}</p></div>);

export function Week() {
  const { user, today } = useMeta();
  const mine = ["teacher", "student", "parent"].includes(user.role);
  const [section, setSection] = useState<number | null>(null);
  const now = new Date(`${today}T00:00:00Z`).toLocaleDateString("en-GB", { weekday: "long", timeZone: "UTC" });
  return <>
    {!mine && <Bar><Pick label="Section"><Picker list="sections" value={section} onChange={setSection} /></Pick></Bar>}
    {!mine && !section ? <Empty>Choose a section to see its week.</Empty> : (
      <Load<{ items: Row[] }> path={`/r/timetable_slots${query({ section_id: section, size: 200, sort: "start_time" })}`}>{({ items }) => (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 2xl:grid-cols-6">{DAYS.filter((d) => d !== "Sunday" || items.some((i) => i.weekday === d)).map((d) => (
          <section key={d} className={cn("rounded-2xl p-3", d === now ? "bg-secondary" : "bg-muted/60")}><h3 className="mb-3 flex justify-between font-semibold">{d}{d === now && <span className="text-sm font-medium text-secondary-foreground">Today</span>}</h3>
            <div className="grid gap-2">{items.filter((i) => i.weekday === d).map((i) => <Slot key={i.id} slot={i} />)}{!items.some((i) => i.weekday === d) && <None>No lessons</None>}</div></section>))}</div>)}</Load>)}
  </>;
}
