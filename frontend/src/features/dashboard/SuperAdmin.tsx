/** The super administrator's dashboard. */
import { Building2, School, ShieldCheck, UserPlus } from "lucide-react";
import { Bars, Trend } from "@/app/charts";
import { Grid, Load, Status } from "@/app/kit";
import { locale } from "@/i18n";
import { ROLES } from "@/lib/catalog";
import { dayKey, useAllRows, useMeta } from "@/lib/core";
import { useCounts } from "./counts";
import { Page, Welcome } from "./layout";
import { Activity, Latest } from "./lists";
import { OverviewStats, type Overview } from "./overview";

export function SuperAdmin() {
  const { school, today } = useMeta();
  const week = dayKey(new Date(new Date(`${today}T00:00`).getTime() - 6 * 864e5));
  const logs = useAllRows("audit_logs", { action: "sign-in", created_at__from: week }), users = useCounts("users", "role", ROLES.map((r) => r[0]));
  const days = Array.from({ length: 7 }, (_, i) => { const d = new Date(); d.setDate(d.getDate() - 6 + i); return d; });
  const roles = ROLES.map((r, i): [string, number] => [r[1], users.counts[i] ?? 0]).filter((r) => r[1]).sort((a, b) => b[1] - a[1]);
  return <Page><Welcome photo about={school ? `You're viewing ${school.name}. Choose All schools above to see the whole platform.` : "Schools, administrators and platform security."} quick={[
    { to: "/m/school_profile?new=1", label: "Add school", icon: School, module: "school_profile", action: "create" }, { to: "/m/users?new=1", label: "Add account", icon: UserPlus, module: "users", action: "create" }, { to: "/m/backup", label: "Back up", icon: ShieldCheck, module: "backup" }]} />
    <Load<Overview> path="/dashboard" rows={2}>{(d) => <OverviewStats d={d} />}</Load>
    <Grid><Trend heading="Sign-ins" about="Last 7 days" x="day" dataKey="count" name="Sign-ins" loading={logs.loading} data={days.map((d) => ({ day: d.toLocaleDateString(locale(), { weekday: "short" }), count: logs.items.filter((l) => dayKey(new Date(l.created_at)) === dayKey(d)).length }))} />
      <Bars heading="Accounts by role" x="role" loading={users.loading} data={roles.map(([role, count]) => ({ role, count }))} series={[{ key: "count", name: "Accounts", color: "var(--chart-1)" }]} />
      <Latest heading="Schools" list="schools" params={{}} icon={Building2} to="/m/school_profile" empty="No schools yet." main={(r) => r.name} sub={(r) => `Code ${r.code}`} side={(r) => <Status value={r.is_active ? "active" : "disabled"} />} /><Activity /></Grid></Page>;
}
