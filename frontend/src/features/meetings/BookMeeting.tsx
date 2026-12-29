/** Booking a parent-teacher meeting. */
import { CalendarCheck, CalendarClock } from "lucide-react";
import { useState } from "react";
import { api, type Row } from "@/api";
import { CHILD, hm } from "@/app/bits";
import { SmartForm } from "@/app/form";
import { Act, Grid, Line, Load, Modal, None, Panel, Rows } from "@/app/kit";
import { Button } from "@/components/ui/button";
import { showDate, useRun } from "@/lib/core";

export function BookMeeting() {
  const run = useRun();
  const [slot, setSlot] = useState<Row | null>(null);
  return <Load<{ items: Row[] }> path="/r/meeting_slots?size=200&sort=date">{({ items }) => {
    const booked = items.filter((s) => s.student_id), free = items.filter((s) => !s.student_id);
    const when = (s: Row) => <>{showDate(s.date)}, {hm(s.start_time)}–{hm(s.end_time)}{s.place && <span translate="no">, {s.place}</span>}</>;
    return <Grid><Panel heading="Free times">{free.length ? <Rows>{free.map((s) => <Line key={s.id} icon={CalendarClock} main={<span translate="no">{s._labels?.staff_id}</span>} sub={when(s)}><Button size="sm" onClick={() => setSlot(s)}>Book meeting</Button></Line>)}</Rows> : <None>No free times right now. You'll see them here when a teacher offers some.</None>}</Panel>
      <Panel heading="Your meetings">{booked.length ? <Rows>{booked.map((s) => <Line key={s.id} icon={CalendarCheck} main={<span translate="no">{s._labels?.staff_id}</span>} sub={<>{when(s)}<span className="block" translate="no">{[s._labels?.student_id, s.topic].filter(Boolean).join(": ")}</span></>}><Act size="sm" variant="outline" onClick={() => run(() => api.post(`/meetings/${s.id}/cancel`), "Meeting cancelled")}>Cancel</Act></Line>)}</Rows> : <None>You have no meetings booked.</None>}</Panel>
      {slot && <Modal heading="Book this meeting" onClose={() => setSlot(null)}><p>{when(slot)}</p><SmartForm submit="Book meeting" fields={[CHILD, { name: "topic", label: "What would you like to talk about?", type: "text" }]}
        onSubmit={async (v) => { if (await run(() => api.post(`/meetings/${slot.id}/book`, v), "Meeting booked")) setSlot(null); }} /></Modal>}</Grid>; }}</Load>;
}
