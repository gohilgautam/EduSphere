/** Short lists of recent or coming records. */
import { AlertTriangle, CalendarDays, Megaphone, ShieldCheck, type LucideIcon } from "lucide-react";
import type { ReactNode } from "react";
import type { Row } from "@/api";
import { Line, More, None, Panel, Rows, Status } from "@/app/kit";
import { showDate, showDay, showTime, title, useMeta, useMoney, useRows } from "@/lib/core";

export function Upcoming() {
  const { today } = useMeta();
  const events = useRows("events", { size: 4, sort: "starts_at", starts_at__from: today }), news = useRows("announcements", { size: 3 });
  if (!events.allowed) return null;
  return <Panel heading="Coming up" action={<More to="/calendar">Calendar</More>}>
    {events.loading || news.loading ? <None>Loading…</None> : !events.items.length && !news.items.length ? <None>No events or announcements yet.</None> : <Rows>
      {events.items.map((e) => <Line key={`e${e.id}`} icon={CalendarDays} main={e.title} sub={[showTime(e.starts_at), e.location].filter(Boolean).join(", ")} />)}
      {news.items.map((a) => <Line key={`a${a.id}`} icon={Megaphone} main={a.title} sub={a.body.length > 90 ? `${a.body.slice(0, 90)}…` : a.body} />)}</Rows>}</Panel>;
}

/** A short list from any resource. */
export function Latest({ heading, list, params, icon, main, sub, side, to, empty }: {
  heading: string; list: string; params: Record<string, string | number>; icon: LucideIcon; main: (r: Row) => ReactNode; sub?: (r: Row) => ReactNode; side?: (r: Row) => ReactNode; to: string; empty: string;
}) {
  const r = useRows(list, { size: 5, ...params });
  if (!r.allowed) return null;
  return <Panel heading={heading} action={<More to={to} />}>{r.loading ? <None>Loading…</None> : r.items.length ? <Rows>{r.items.map((x) => <Line key={x.id} icon={icon} main={main(x)} sub={sub?.(x)}>{side?.(x)}</Line>)}</Rows> : <None>{r.error?.message ?? empty}</None>}</Panel>;
}

export const Leave = () => <Latest heading="Leave requests" list="leave_requests" params={{ status: "pending" }} icon={CalendarDays} to="/m/leave" empty="No leave requests are waiting." main={(r) => r._labels?.staff_id} sub={(r) => `${title(r.kind)}, ${showDay(r.start_date)} to ${showDate(r.end_date)}`} side={(r) => <Status value={r.status} />} />;
export const Activity = () => <Latest heading="Recent activity" list="audit_logs" params={{ size: 6 }} icon={ShieldCheck} to="/m/logs" empty="No activity yet." main={(r) => title(r.action)} sub={(r) => `${r.username ?? "Unknown"}, ${showTime(r.created_at)}`} side={(r) => r.entity && <span className="text-sm text-muted-foreground max-sm:hidden">{title(r.entity)}</span>} />;
export const PendingFees = () => { const money = useMoney(); return <Latest heading="Pending fees" list="invoices" params={{ status: "unpaid", sort: "due_date" }} icon={AlertTriangle} to="/m/fees?tab=invoices&status=unpaid" empty="No unpaid invoices." main={(r) => r._labels?.student_id?.replace(/ \(.*/, "")} sub={(r) => `${r.title}, due ${showDay(r.due_date)}`} side={(r) => <b className="font-semibold tabular-nums">{money(r.amount - r.discount - r.paid)}</b>} />; };
export const Announcements = () => <Latest heading="Announcements" list="announcements" params={{ size: 4 }} icon={Megaphone} to="/m/events?tab=announcements" empty="No announcements yet." main={(r) => r.title} sub={(r) => <span className="line-clamp-2">{r.body}</span>} />;
