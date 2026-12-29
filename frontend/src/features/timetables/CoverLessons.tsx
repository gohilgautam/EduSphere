/** Choosing who covers for a teacher who is away. */
import { CalendarCheck } from "lucide-react";
import { useState } from "react";
import { api, query, type Row } from "@/api";
import { hm, Name } from "@/app/bits";
import { Choice, DatePicker } from "@/app/form";
import { Empty, Hint, Load, Records } from "@/app/kit";
import { Label } from "@/components/ui/label";
import { useMeta, useRun } from "@/lib/core";

export function CoverLessons() {
  const { today } = useMeta(), run = useRun();
  const [day, setDay] = useState(today);
  return <><div className="mb-5 grid gap-1.5 sm:w-64"><Label>Date</Label><DatePicker label="Date" value={day} onChange={(d) => d && setDay(d)} /></div><Hint>Lessons whose teacher is on approved leave or marked away. Only teachers who are free at that time are listed.</Hint>
    <Load<Row[]> key={day} path={`/cover${query({ day })}`}>{(rows) => !rows.length ? <Empty icon={CalendarCheck}>No lessons need cover on this day.</Empty> : <Records rows={rows} keyOf={(r) => r.id} columns={[
      { label: "Lesson", cell: (r) => <Name>{r._labels?.section_id}, {r._labels?.subject_id}</Name> }, { label: "Time", cell: (r) => `${hm(r.start_time)}–${hm(r.end_time)}` }, { label: "Away", cell: (r) => <span translate="no">{r._labels?.staff_id ?? "–"}</span> },
      { label: "Covered by", cell: (r) => { const list: { id: number; name: string }[] = r.cover_id && !r.free.some((f: any) => f.id === r.cover_id) ? [{ id: r.cover_id, name: r.cover }, ...r.free] : r.free;
        return day < today ? <span translate="no">{r.cover ?? "–"}</span> : list.length ? <Choice className="min-w-44" label="Covered by" empty="Nobody yet" value={String(r.cover_id ?? "")} options={list.map((f) => String(f.id))} names={Object.fromEntries(list.map((f) => [f.id, f.name]))} onChange={(v) => run(() => api.put("/cover", { slot_id: r.id, date: day, staff_id: v ? Number(v) : null }), v ? "Teacher told about this lesson" : "Cover removed")} /> : "Nobody is free"; } }]} />}</Load></>;
}
