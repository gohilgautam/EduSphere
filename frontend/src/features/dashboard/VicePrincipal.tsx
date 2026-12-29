/** The vice principal's dashboard. */
import { CalendarCheck, CalendarDays, ClipboardList, FileText } from "lucide-react";
import { Grid, Load } from "@/app/kit";
import { showDate, showTime, useMeta } from "@/lib/core";
import { PapersDonut } from "./counts";
import { Page, Welcome } from "./layout";
import { Latest, Upcoming } from "./lists";
import { AttendanceTrend, OverviewStats, type Overview } from "./overview";

export function VicePrincipal() {
  const { today } = useMeta();
  return <Page><Welcome about="Classes, timetables and exams at a glance." quick={[{ to: "/m/timetables", label: "Timetables", icon: CalendarDays, module: "timetables" }, { to: "/m/examinations?tab=exam_papers&new=1", label: "Schedule paper", icon: FileText, module: "examinations", action: "create" }, { to: "/m/student_attendance", label: "Attendance", icon: CalendarCheck, module: "student_attendance", action: "create" }]} />
    <Load<Overview> path="/dashboard">{(d) => <><OverviewStats d={d} /><Grid><AttendanceTrend d={d} /><PapersDonut /></Grid></>}</Load>
    <Grid><Latest heading="Homework due next" list="assignments" params={{ sort: "due_at", due_at__from: today }} icon={ClipboardList} to="/m/homework" empty="No homework is due." main={(r) => r.title} sub={(r) => `${r._labels?.section_id}, due ${showTime(r.due_at)}`} />
      <Latest heading="Exam timetable" list="exam_papers" params={{ sort: "date", date__from: today }} icon={FileText} to="/m/examinations?tab=exam_papers" empty="No exams are scheduled." main={(r) => r.title} sub={(r) => showDate(r.date)} /><Upcoming /></Grid></Page>;
}
