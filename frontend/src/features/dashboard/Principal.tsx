/** The principal's dashboard. */
import { CalendarDays, ClipboardCheck, Send, UserPlus } from "lucide-react";
import { Grid, Load, Status } from "@/app/kit";
import { PapersDonut } from "./counts";
import { Page, Welcome } from "./layout";
import { Latest, Leave, Upcoming } from "./lists";
import { AttendanceTrend, OverviewStats, Tasks, type Overview } from "./overview";

export function Principal() {
  return <Page><Welcome photo about="Approvals, attendance and results across the school." quick={[{ to: "/m/examinations?tab=exam_papers&status=submitted", label: "Approve marks", icon: ClipboardCheck, module: "examinations", action: "approve" }, { to: "/m/leave", label: "Leave requests", icon: CalendarDays, module: "leave" }, { to: "/m/notifications?tab=Send", label: "Send message", icon: Send, module: "notifications", action: "create" }]} />
    <Load<Overview> path="/dashboard">{(d) => <><OverviewStats d={d} /><Grid><AttendanceTrend d={d} /><PapersDonut /><Tasks d={d} /><Leave /></Grid></>}</Load>
    <Grid><Latest heading="Applications to review" list="applications" params={{ status: "pending" }} icon={UserPlus} to="/m/admissions" empty="No applications are waiting." main={(r) => r.applicant_name} sub={(r) => `Guardian: ${r.guardian_name}`} side={(r) => <Status value={r.status} />} /><Upcoming /></Grid></Page>;
}
