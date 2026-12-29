/** Headline numbers, tasks and the attendance chart. */
import { AlertTriangle, CalendarCheck, ClipboardCheck, GraduationCap, School, Users, Wallet, type LucideIcon } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router-dom";
import { Trend } from "@/app/charts";
import { Line, None, Panel, Rows, Stats, type StatItem } from "@/app/kit";
import { showDay, title, useMoney } from "@/lib/core";
import { Toggle } from "./layout";

export type Overview = { stats: { label: string; value: number | string; money?: boolean; module?: string }[]; tasks: { module: string; count: number; text: string }[]; attendance: { date: string; marked: number; present: number }[] };
const STAT_ICONS: Record<string, LucideIcon> = { "Active students": GraduationCap, "Active staff": Users, "Present today": CalendarCheck, "Fees outstanding": Wallet, "Fees overdue": AlertTriangle, Schools: School, Accounts: Users };

export function OverviewStats({ d }: { d: Overview }) {
  const money = useMoney();
  return <Stats items={d.stats.map((s): StatItem => ({ label: s.label, icon: STAT_ICONS[s.label] ?? School, to: s.module && `/m/${s.module}`,
    ...(typeof s.value === "string" && s.value.endsWith("%") ? { value: parseFloat(s.value), format: (v: number) => `${s.value.toString().includes(".") ? v.toFixed(1) : Math.round(v)}%` } : { value: s.value, format: s.money ? (v: number) => money(v, v >= 1e5) : undefined }) }))} />;
}

export const Tasks = ({ d }: { d: Overview }) => <Panel heading="Waiting for you">{d.tasks.length ? <Rows>{d.tasks.map((t) => (
  <Line key={t.text} icon={ClipboardCheck} main={<Link className="hover:underline" to={`/m/${t.module}`}>{title(t.text)}</Link>}><b className="rounded-full bg-secondary px-2.5 py-0.5 text-sm text-secondary-foreground">{t.count}</b></Line>))}</Rows> : <None>Nothing is waiting.</None>}</Panel>;

export function AttendanceTrend({ d, className }: { d: Overview; className?: string }) {
  const [span, setSpan] = useState<"1 week" | "2 weeks">("2 weeks");
  const data = d.attendance.slice(span === "1 week" ? -6 : 0).map((a) => ({ day: showDay(a.date), percent: Math.round((1000 * a.present) / a.marked) / 10 }));
  const low = Math.max(0, Math.floor((Math.min(100, ...data.map((x) => x.percent)) - 3) / 5) * 5);
  return <Trend className={className} heading="Student attendance" about={`Present or late. The scale starts at ${low}%.`} x="day" dataKey="percent" name="Attendance" domain={[low, 100]} format={(v) => `${v}%`} data={data} tools={<Toggle label="Period" value={span} options={["1 week", "2 weeks"]} onChange={setSpan} />} />;
}
