/** The teacher's dashboard. */
import { BookOpen, CalendarCheck, CalendarDays, ClipboardList, FileText, Users } from "lucide-react";
import { useState } from "react";
import type { Row } from "@/api";
import { Grid, Line, Load, Modal, More, None, Panel, Rows, Stats, Status } from "@/app/kit";
import { Button } from "@/components/ui/button";
import { MarkSheet } from "@/features/results/MarkSheet";
import { Slot } from "@/features/timetables/Week";
import { Waiting } from "@/features/todo/todo";
import { title } from "@/lib/core";
import { Page, Welcome } from "./layout";
import { Upcoming } from "./lists";

export function Teacher() {
  const [paper, setPaper] = useState<Row | null>(null);
  return <Page><Welcome about="Your lessons, classes and marking for today." quick={[{ to: "/m/student_attendance", label: "Take attendance", icon: CalendarCheck, module: "student_attendance", action: "create" }, { to: "/m/homework?tab=assignments&new=1", label: "Set homework", icon: ClipboardList, module: "homework", action: "create" }, { to: "/m/online_learning?new=1", label: "Share lesson", icon: BookOpen, module: "online_learning", action: "create" }]} />
    <Load<any> path="/portal">{(d) => <><Stats items={[{ label: "Lessons today", value: d.today.length, icon: CalendarDays, to: "/m/timetables" }, { label: "Classes to mark", value: d.sections.filter((s: any) => !s.marked).length, icon: CalendarCheck, to: "/m/student_attendance" }, { label: "Mark sheets to fill", value: d.papers.length, icon: FileText }, { label: "Homework to mark", value: d.to_grade.length, icon: ClipboardList, to: "/m/homework?tab=submissions" }]} />
      <Grid>{d.cover?.length > 0 && <Panel heading="Lessons you cover today"><div className="grid gap-2">{d.cover.map((s: Row) => <Slot key={s.id} slot={s} />)}</div></Panel>}<Waiting /><Panel heading={`${d.day}'s lessons`} action={<More to="/m/timetables">Week</More>}>{d.today.length ? <div className="grid gap-2">{d.today.map((s: Row) => <Slot key={s.id} slot={s} />)}</div> : <None>No lessons today.</None>}</Panel>
        <Panel heading="Your classes">{d.sections.length ? <Rows>{d.sections.map((s: any) => <Line key={s.id} icon={Users} main={s.name}><Status value={s.marked ? "present" : "pending"}>{s.marked ? "Attendance taken" : "Not taken yet"}</Status></Line>)}</Rows> : <None>No classes are assigned to you yet. Ask the school office to add you under Subjects.</None>}</Panel>
        <Panel heading="Marks to enter">{d.papers.length ? <Rows>{d.papers.map((p: Row) => <Line key={p.id} icon={FileText} main={p.title} sub={title(p.status)}><Button size="sm" onClick={() => setPaper(p)}>Enter marks</Button></Line>)}</Rows> : <None>All marks are in.</None>}</Panel>
        <Panel heading="Homework to mark" action={<More to="/m/homework?tab=submissions" />}>{d.to_grade.length ? <Rows>{d.to_grade.slice(0, 6).map((s: Row) => <Line key={s.id} icon={ClipboardList} main={s._labels?.assignment_id} sub={s._labels?.student_id} />)}</Rows> : <None>Nothing to mark.</None>}</Panel><Upcoming /></Grid></>}</Load>
    {paper && <Modal wide heading={paper.title} onClose={() => setPaper(null)}><MarkSheet paperId={paper.id} /></Modal>}</Page>;
}
