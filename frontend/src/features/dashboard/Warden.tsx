/** The hostel warden's dashboard. */
import { BedDouble, CalendarCheck, DoorOpen, Users } from "lucide-react";
import { Bars } from "@/app/charts";
import { Grid, Line, More, None, Panel, Rows, Stats, Status } from "@/app/kit";
import { showDate, useAllRows, useMeta, useRows } from "@/lib/core";
import { Page, Welcome } from "./layout";
import { Upcoming } from "./lists";

export function Warden() {
  const { today } = useMeta();
  const rooms = useAllRows("hostel_rooms"), stays = useAllRows("hostel_allocations"), roll = useRows("hostel_attendance", { size: 200, date: today });
  const now = stays.items.filter((s) => !s.end_date), beds = rooms.items.reduce((t, r) => t + r.beds, 0), taken = (id: number) => now.filter((s) => s.room_id === id).length;
  return <Page><Welcome about="Rooms and residents in your hostel." quick={[{ to: "/m/hostel?tab=Take attendance", label: "Take attendance", icon: CalendarCheck, module: "hostel", action: "create" }, { to: "/m/hostel?tab=hostel_allocations&new=1", label: "Assign room", icon: BedDouble, module: "hostel", action: "create" }]} />
    <Stats loading={rooms.loading || stays.loading} items={[{ label: "Residents", value: now.length, icon: Users, to: "/m/hostel" }, { label: "Beds free", value: Math.max(beds - now.length, 0), icon: BedDouble }, { label: "Beds filled", value: beds ? Math.round((100 * now.length) / beds) : 0, format: (v) => `${Math.round(v)}%`, icon: DoorOpen }, { label: "Marked today", value: roll.total, icon: CalendarCheck, to: "/m/hostel?tab=Take attendance" }]} />
    <Grid><Bars heading="Beds by room" x="room" loading={rooms.loading} data={rooms.items.slice(0, 10).map((r) => ({ room: r.name, taken: taken(r.id), free: Math.max(r.beds - taken(r.id), 0) }))} series={[{ key: "taken", name: "Taken", color: "var(--chart-1)" }, { key: "free", name: "Free", color: "var(--chart-2)" }]} />
      <Panel heading="Residents" action={<More to="/m/hostel" />}>{now.length ? <Rows>{now.slice(0, 6).map((s) => <Line key={s.id} icon={BedDouble} main={s._labels?.student_id} sub={`Since ${showDate(s.start_date)}`}><Status value="room">{s._labels?.room_id}</Status></Line>)}</Rows> : <None>No residents yet.</None>}</Panel><Upcoming /></Grid></Page>;
}
