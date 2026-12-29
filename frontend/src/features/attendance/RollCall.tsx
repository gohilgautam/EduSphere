/** Taking attendance for a section, a hostel or the staff. */
import { UserCheck, UsersRound } from "lucide-react";
import { useState } from "react";
import { api, query } from "@/api";
import { Bar, Pick } from "@/app/bits";
import { DatePicker, Picker } from "@/app/form";
import { Act, Avatar, Empty, Load, Records, Status } from "@/app/kit";
import { title, useMeta, useRun } from "@/lib/core";
import { cn } from "@/lib/utils";

const MARKS: Record<string, string[]> = { student: ["present", "absent", "late", "excused"], hostel: ["present", "absent", "late", "excused"], staff: ["present", "absent", "late", "leave"] };
const TINT: Record<string, string> = { present: "border-emerald-500/60 bg-emerald-500/12 text-good", absent: "border-red-500/60 bg-red-500/12 text-bad" };
export type Person = { id: number; name: string; number: string; status: string | null; note: string | null; on_leave?: boolean };

function RollSheet({ kind, date, filter, people }: { kind: string; date: string; filter: Record<string, number | null>; people: Person[] }) {
  const run = useRun();
  const [marks, setMarks] = useState<Record<number, string>>(() => Object.fromEntries(people.map((p) => [p.id, p.status ?? (p.on_leave ? "excused" : "present")])));
  if (!people.length) return <Empty icon={UsersRound}>Nobody to mark here.</Empty>;
  const count = (m: string) => people.filter((p) => marks[p.id] === m).length;
  return <>
    <div className="mb-4 flex flex-wrap gap-2">{MARKS[kind].map((m) => <Status key={m} value={m}>{title(m)} {count(m)}</Status>)}</div>
    <Records rows={people} keyOf={(p) => p.id} columns={[
      { label: "Name", cell: (p) => <span className="flex items-center gap-3 font-medium max-md:justify-end"><Avatar name={p.name} className="size-8" />{p.name}{p.on_leave && <Status value="leave">On approved leave</Status>}</span> }, { label: "Number", cell: (p) => p.number },
      { label: "Attendance", cell: (p) => <div className="flex flex-wrap justify-end gap-1.5 md:justify-start" role="radiogroup" aria-label={`Attendance for ${p.name}`}>
        {MARKS[kind].map((m) => <label key={m} className={cn("cursor-pointer rounded-full border px-3 py-1 text-sm transition-colors has-focus-visible:ring-3 has-focus-visible:ring-ring/50", marks[p.id] === m ? cn("font-semibold", TINT[m] ?? "border-amber-500/60 bg-amber-500/15 text-warn") : "text-muted-foreground hover:bg-muted")}>
          <input type="radio" className="sr-only" name={`p${p.id}`} checked={marks[p.id] === m} onChange={() => setMarks({ ...marks, [p.id]: m })} />{title(m)}</label>)}</div> }]} />
    <div className="border bg-card sticky bottom-3 z-10 mt-4 flex flex-wrap items-center justify-between gap-3 rounded-2xl p-3 pl-5 shadow-lg">
      <span className="text-sm text-muted-foreground">{people.every((p) => p.status) ? "Already marked. Saving updates it." : "Not marked yet. Everyone starts as present."}</span>
      <Act onClick={() => run(() => api.put(`/attendance/${kind}`, { date, ...filter, entries: people.map((p) => ({ id: p.id, status: marks[p.id], note: p.note })) }), "Attendance saved")}>Save attendance</Act></div>
  </>;
}

export const rollCall = (kind: "student" | "staff" | "hostel") => function Roll() {
  const { today } = useMeta();
  const [date, setDate] = useState(today);
  const [group, setGroup] = useState<number | null>(null);
  const key = kind === "student" ? "section_id" : "hostel_id";
  const filter = kind === "staff" ? {} : { [key]: group };
  const path = `/attendance/${kind}${query({ date, ...filter })}`;
  return <>
    <Bar><Pick label="Date"><DatePicker label="Date" value={date} max={today} onChange={(d) => d && setDate(d)} /></Pick>
      {kind !== "staff" && <Pick label={kind === "student" ? "Section" : "Hostel"}><Picker list={kind === "student" ? "sections" : "hostels"} value={group} onChange={setGroup} /></Pick>}</Bar>
    {kind === "student" && !group ? <Empty icon={UserCheck}>Choose a section to take attendance.</Empty>
      : <Load<Person[]> key={path} path={path}>{(people) => <RollSheet key={JSON.stringify(people)} kind={kind} date={date} filter={filter} people={people} />}</Load>}
  </>;
};
