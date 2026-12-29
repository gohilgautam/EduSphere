/** Joining clubs and events. */
import { PartyPopper, UsersRound } from "lucide-react";
import type { ReactNode } from "react";
import { api, type Row } from "@/api";
import { Act, Empty, Load, Panel, Status } from "@/app/kit";
import { showTime, useRun } from "@/lib/core";

export function Activities() {
  const run = useRun();
  const card = (kind: "clubs" | "events", x: Row, name: string, sub: ReactNode) => <Panel key={x.id} heading={<span translate="no">{name}</span>} action={x.joined && <Status value="approved">Joined</Status>}>
    <div className="text-sm text-muted-foreground">{sub}</div><p className="my-3 whitespace-pre-wrap" translate="no">{x.about ?? x.description}</p>
    <div className="flex items-center justify-between gap-3"><span className="text-sm text-muted-foreground">{x.left === null ? `${x.members} joined` : `${x.left} places left`}</span>
      {x.joined ? <Act size="sm" variant="outline" onClick={() => run(() => api.post(`/activities/${kind}/${x.id}/leave`), "You have left")}>{kind === "clubs" ? "Leave club" : "Cancel sign-up"}</Act> : kind === "clubs" && !x.is_open ? <Status value="draft">Closed</Status> : <Act size="sm" disabled={x.left === 0} onClick={() => run(() => api.post(`/activities/${kind}/${x.id}/join`), "You have joined")}>{x.left === 0 ? "Full" : "Join"}</Act>}</div></Panel>;
  return <Load<{ clubs: Row[]; events: Row[] }> path="/activities">{(d) => <div className="grid gap-6">
    <section><h2 className="mb-3 text-lg font-semibold">Clubs</h2>{d.clubs.length ? <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">{d.clubs.map((c) => card("clubs", c, c.name, <span translate="no">{[c.meets, c._labels?.staff_id].filter(Boolean).join(", ")}</span>))}</div> : <Empty icon={UsersRound}>No clubs yet.</Empty>}</section>
    <section><h2 className="mb-3 text-lg font-semibold">Events</h2>{d.events.length ? <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">{d.events.map((e) => card("events", e, e.title, <>{showTime(e.starts_at)}{e.location && <span translate="no">, {e.location}</span>}</>))}</div> : <Empty icon={PartyPopper}>No events are open for sign-up.</Empty>}</section></div>}</Load>;
}
