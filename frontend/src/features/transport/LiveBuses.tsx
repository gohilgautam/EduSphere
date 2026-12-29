/** Where each bus was last seen. */
import { Bus, MapPin } from "lucide-react";
import type { Row } from "@/api";
import { Empty, Line, Load, Rows } from "@/app/kit";
import { Button } from "@/components/ui/button";
import { showTime } from "@/lib/core";

export function LiveBuses() {
  return <Load<Row[]> path="/transport/live">{(rows) => !rows.length ? <Empty icon={Bus}>No bus has reported its position yet. Trackers send it to the GPS address in the README.</Empty> : (
    <Rows>{rows.map((r) => <Line key={r.id} icon={Bus} main={r._labels?.vehicle_id} sub={`${showTime(r.recorded_at)}${r.speed_kmh === null ? "" : `, ${r.speed_kmh} km/h`}`}>
      <Button size="sm" variant="outline" asChild><a href={`https://www.openstreetmap.org/?mlat=${r.latitude}&mlon=${r.longitude}#map=16/${r.latitude}/${r.longitude}`} target="_blank" rel="noreferrer"><MapPin />Map</a></Button></Line>)}</Rows>)}</Load>;
}
