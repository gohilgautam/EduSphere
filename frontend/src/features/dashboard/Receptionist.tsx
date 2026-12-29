/** The receptionist's dashboard. */
import { DoorOpen, FileText, GraduationCap, IdCard, LogIn, UserPlus, Users } from "lucide-react";
import { Grid, Stats, Status } from "@/app/kit";
import { showTime, useAllRows, useMeta, useRows } from "@/lib/core";
import { CountDonut, TONE } from "./counts";
import { Page, Welcome } from "./layout";
import { Latest, Upcoming } from "./lists";

export function Receptionist() {
  const { today } = useMeta();
  const visitors = useAllRows("visitors", { arrived_at__from: today }), pending = useRows("applications", { size: 1, status: "pending" }), ready = useRows("applications", { size: 1, status: "approved" });
  return <Page><Welcome about="Visitors and admissions at the front desk." quick={[{ to: "/m/visitors?new=1", label: "Sign in visitor", icon: LogIn, module: "visitors", action: "create" }, { to: "/m/admissions?new=1", label: "New application", icon: UserPlus, module: "admissions", action: "create" }]} />
    <Stats loading={visitors.loading} items={[{ label: "Visitors today", value: visitors.total, icon: Users, to: "/m/visitors" }, { label: "In the building", value: visitors.items.filter((v) => !v.departed_at).length, icon: DoorOpen }, { label: "Applications waiting", value: pending.total, icon: FileText, to: "/m/admissions?status=pending" }, { label: "Ready to enroll", value: ready.total, icon: GraduationCap, to: "/m/admissions?status=approved" }]} />
    <Grid><Latest heading="Latest visitors" list="visitors" params={{}} icon={IdCard} to="/m/visitors" empty="No visitors yet." main={(r) => r.name} sub={(r) => `Visiting ${r.host}, ${showTime(r.arrived_at)}`} side={(r) => <Status value={r.departed_at ? "left" : "present"}>{r.departed_at ? "Left" : "Inside"}</Status>} />
      <CountDonut heading="Applications" center="Applications" list="applications" field="status" slices={[["pending", "Waiting for review", TONE.warn], ["approved", "Approved", TONE.b], ["enrolled", "Enrolled", TONE.good], ["rejected", "Rejected", TONE.bad]]} />
      <Latest heading="Recent applications" list="applications" params={{}} icon={UserPlus} to="/m/admissions" empty="No applications yet." main={(r) => r.applicant_name} sub={(r) => r.guardian_phone} side={(r) => <Status value={r.status} />} /><Upcoming /></Grid></Page>;
}
