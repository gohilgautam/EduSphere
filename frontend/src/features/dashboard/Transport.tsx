/** The transport manager's dashboard. */
import { Bus, IdCard, Route as RouteIcon, Users } from "lucide-react";
import { Bars } from "@/app/charts";
import { Grid, Line, None, Panel, Rows, Stats, Status } from "@/app/kit";
import { LiveBuses } from "@/features/transport/LiveBuses";
import { dayKey, showDate, useMeta, useRows } from "@/lib/core";
import { useCounts } from "./counts";
import { Page, Welcome } from "./layout";
import { Upcoming } from "./lists";

export function Transport() {
  const { today } = useMeta();
  const soon = dayKey(new Date(Date.now() + 60 * 864e5));
  const vehicles = useRows("vehicles", { size: 1 }), routes = useRows("routes", { size: 200, sort: "id" }), shown = routes.items.slice(0, 12), riders = useRows("route_students", { size: 1 }), perRoute = useCounts("route_students", "route_id", shown.map((r) => String(r.id))), drivers = useRows("drivers", { size: 200 });
  const expiring = drivers.items.filter((d) => d.license_expires_on && d.license_expires_on <= soon);
  return <Page><Welcome about="Buses, routes and drivers." quick={[{ to: "/m/transport?tab=Live positions", label: "Track buses", icon: Bus, module: "transport" }, { to: "/m/transport?tab=routes&new=1", label: "Add route", icon: RouteIcon, module: "transport", action: "create" }]} />
    <Stats loading={routes.loading} items={[{ label: "Buses", value: vehicles.total, icon: Bus, to: "/m/transport?tab=vehicles" }, { label: "Routes", value: routes.total, icon: RouteIcon, to: "/m/transport?tab=routes" }, { label: "Riders", value: riders.total, icon: Users, to: "/m/transport?tab=route_students" }, { label: "Drivers", value: drivers.total, icon: IdCard, to: "/m/transport?tab=drivers" }]} />
    <Grid><Panel heading="Where buses are now"><LiveBuses /></Panel>
      <Bars heading="Riders by route" x="route" loading={routes.loading || perRoute.loading} data={shown.map((r, i) => ({ route: r.name, riders: perRoute.counts[i] ?? 0 }))} series={[{ key: "riders", name: "Riders", color: "var(--chart-1)" }]} />
      <Panel heading="Licenses to renew">{expiring.length ? <Rows>{expiring.map((d) => <Line key={d.id} icon={IdCard} main={d.name} sub={d.license_no}><Status value={d.license_expires_on < today ? "overdue" : "pending"}>{showDate(d.license_expires_on)}</Status></Line>)}</Rows> : <None>No license expires in the next 60 days.</None>}</Panel><Upcoming /></Grid></Page>;
}
