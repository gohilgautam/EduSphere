import { BarChart3, Table2 } from "lucide-react";
import { useState, type ReactNode } from "react";
import { Bar, BarChart, CartesianGrid, Cell, Line, LineChart, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Button } from "@/components/ui/button";
import { locale, t } from "@/i18n";
import { useCalm } from "@/lib/prefs";
import { Loading, None, Panel } from "./kit";

type Point = Record<string, string | number>;
type Series = { key: string; name: string; color: string };
type Fmt = (v: number) => string;
const plain: Fmt = (v) => v.toLocaleString(locale());
const axis = { stroke: "var(--muted-foreground)", fontSize: 12, tickLine: false, axisLine: false } as const;

function Tip({ active, payload, label, format }: any) {
  if (!active || !payload?.length) return null;
  return (
    <div className="rounded-xl border bg-popover px-3 py-2 text-sm shadow-lg">
      {label !== undefined && <p className="mb-1 font-semibold">{label}</p>}
      {payload.map((p: any) => <p key={p.name} className="flex items-center gap-2"><i className="size-2.5 rounded-sm" style={{ background: p.payload?.color ?? p.color ?? p.fill }} />{p.name}<b className="ml-auto pl-4 tabular-nums">{format(p.value)}</b></p>)}
    </div>
  );
}

/** Card around a chart, with a switch to the same numbers as a table. */
export function ChartCard({ heading, about, loading, rows, head, children, className, tools }: {
  tools?: ReactNode; heading: string; about?: string; loading?: boolean; rows: (string | number)[][]; head: string[]; children: ReactNode; className?: string;
}) {
  const [table, setTable] = useState(false);
  return (
    <Panel className={className} heading={<>{heading}{about && <span className="block text-sm font-normal text-muted-foreground">{about}</span>}</>}
      action={(rows.length > 0 || tools) && <span className="flex items-center gap-1">{tools}{rows.length > 0 && <Button variant="ghost" size="icon-sm" aria-label={table ? "Show chart" : "Show as table"} title={table ? "Show chart" : "Show as table"} onClick={() => setTable(!table)}>{table ? <BarChart3 /> : <Table2 />}</Button>}</span>}>
      {loading ? <Loading rows={3} /> : !rows.length ? <None>No data to chart yet.</None> : table ? (
        <div className="max-h-64 overflow-auto"><table className="w-full text-sm"><thead><tr>{head.map((h, i) => <th key={h} className={`pb-2 font-semibold ${i ? "text-right" : "text-left"}`}>{h}</th>)}</tr></thead>
          <tbody>{rows.map((r, i) => <tr key={i} className="border-t">{r.map((c, j) => <td key={j} className={`py-1.5 ${j ? "text-right tabular-nums" : ""}`}>{c}</td>)}</tr>)}</tbody></table></div>) : children}
    </Panel>
  );
}

const Legend = ({ series }: { series: Series[] }) => series.length < 2 ? null : (
  <ul className="mb-3 flex flex-wrap gap-4 text-sm">{series.map((s) => <li key={s.key} className="flex items-center gap-2"><i className="size-2.5 rounded-sm" style={{ background: s.color }} />{s.name}</li>)}</ul>
);

export function Trend({ data, x, name, dataKey, format = plain, domain, ...card }: {
  tools?: ReactNode; heading: string; about?: string; loading?: boolean; className?: string; data: Point[]; x: string; dataKey: string; name: string; format?: Fmt; domain?: [number, number];
}) {
  const calm = useCalm();
  return (
    <ChartCard {...card} head={[title(x), name]} rows={data.map((d) => [d[x], format(Number(d[dataKey]))])}>
      <div className="h-60"><ResponsiveContainer>
        <LineChart data={data} margin={{ left: -8, right: 14, top: 8 }}>
          <CartesianGrid vertical={false} stroke="var(--border)" />
          <XAxis dataKey={x} {...axis} minTickGap={20} padding={{ left: 8, right: 8 }} /><YAxis {...axis} tickFormatter={format} width={56} domain={domain} ticks={domain && marks(domain)} interval={0} allowDecimals={false} />
          <Tooltip content={<Tip format={format} />} cursor={{ stroke: "var(--muted-foreground)", strokeDasharray: "3 3" }} />
          <Line type="linear" dataKey={dataKey} name={name} stroke="var(--chart-1)" strokeWidth={2} isAnimationActive={!calm} animationDuration={500} dot={data.length < 9 ? { r: 3.5, fill: "var(--card)", strokeWidth: 2 } : false} activeDot={{ r: 5, stroke: "var(--card)", strokeWidth: 2 }} />
        </LineChart></ResponsiveContainer></div>
    </ChartCard>
  );
}
/** Evenly spaced marks for a scale that has a fixed start and end. */
const marks = ([lo, hi]: [number, number]) => { const step = [1, 2, 5, 10, 20, 25].find((s) => (hi - lo) / s <= 5) ?? (hi - lo) / 5; return Array.from({ length: Math.floor((hi - lo) / step) + 1 }, (_, i) => hi - i * step).reverse(); };
const title = (s: string) => s[0].toUpperCase() + s.slice(1);

export function Bars({ data, x, series, format = plain, axisFormat, ...card }: {
  tools?: ReactNode; heading: string; about?: string; loading?: boolean; className?: string; data: Point[]; x: string; series: Series[]; format?: Fmt; axisFormat?: Fmt;
}) {
  const calm = useCalm();
  // Many long names collide under upright bars, so those charts lie on their side.
  const flat = data.length > 4 && data.some((d) => String(d[x]).length > 4);
  const names = { dataKey: x, interval: 0, ...axis } as const, short = (n: number) => (v: string) => { const s = t(String(v)); return s.length > n ? `${s.slice(0, n - 1)}…` : s; };
  return (
    <ChartCard {...card} head={[title(x), ...series.map((s) => s.name)]} rows={data.map((d) => [d[x], ...series.map((s) => format(Number(d[s.key])))])}>
      <Legend series={series} />
      <div style={{ height: flat ? Math.max(240, data.length * (series.length > 1 ? 36 : 28) + 30) : 240 }}><ResponsiveContainer>
        <BarChart data={data} layout={flat ? "vertical" : "horizontal"} margin={{ left: flat ? 0 : -8, right: 12, top: 6 }} barGap={2} maxBarSize={flat ? 16 : 28}>
          <CartesianGrid vertical={flat} horizontal={!flat} stroke="var(--border)" />
          {flat ? <><XAxis type="number" {...axis} tickFormatter={axisFormat ?? format} allowDecimals={false} /><YAxis type="category" {...names} width={150} tickFormatter={short(20)} /></>
            : <><XAxis {...names} tickFormatter={short(11)} /><YAxis {...axis} tickFormatter={axisFormat ?? format} width={56} allowDecimals={false} /></>}
          <Tooltip content={<Tip format={format} />} cursor={{ fill: "var(--muted)" }} />
          {series.map((s) => <Bar key={s.key} dataKey={s.key} name={s.name} fill={s.color} radius={flat ? [0, 4, 4, 0] : [4, 4, 0, 0]} isAnimationActive={!calm} animationDuration={500} />)}
        </BarChart></ResponsiveContainer></div>
    </ChartCard>
  );
}

export type Slice = { name: string; value: number; color: string };
export function Donut({ data, format = plain, center, ...card }: {
  tools?: ReactNode; heading: string; about?: string; loading?: boolean; className?: string; data: Slice[]; format?: Fmt; center?: string;
}) {
  const calm = useCalm();
  const total = data.reduce((t, d) => t + d.value, 0);
  return (
    <ChartCard {...card} head={["Group", "Value"]} rows={total ? data.map((d) => [d.name, format(d.value)]) : []}>
      <div className="@container"><div className="grid items-center gap-5 @sm:grid-cols-[180px_1fr]">
        <div className="relative mx-auto size-[180px]"><ResponsiveContainer><PieChart>
          <Pie data={data.filter((d) => d.value > 0)} dataKey="value" innerRadius={60} outerRadius={84} paddingAngle={2} stroke="var(--card)" strokeWidth={2} isAnimationActive={!calm} animationDuration={500}>
            {data.filter((d) => d.value > 0).map((d) => <Cell key={d.name} fill={d.color} />)}</Pie>
          <Tooltip content={<Tip format={format} />} /></PieChart></ResponsiveContainer>
          <div className="pointer-events-none absolute inset-0 grid place-content-center text-center"><b className="text-xl">{format(total)}</b><span className="text-xs text-muted-foreground">{center ?? "Total"}</span></div></div>
        <ul className="grid gap-2 text-sm">{data.map((d) => <li key={d.name} className="flex items-center gap-2"><i className="size-2.5 rounded-sm" style={{ background: d.color }} />{d.name}<b className="ml-auto tabular-nums">{format(d.value)}</b></li>)}</ul>
      </div></div>
    </ChartCard>
  );
}

/** One percentage as a ring. */
export function Ring({ value, label, size = 120 }: { value: number | null; label: string; size?: number }) {
  const r = 46, c = 2 * Math.PI * r;
  return (
    <div className="relative" style={{ width: size, height: size }} role="img" aria-label={`${label}: ${value === null ? "no data" : `${value}%`}`}>
      <svg viewBox="0 0 110 110" className="-rotate-90"><circle cx="55" cy="55" r={r} fill="none" stroke="var(--muted)" strokeWidth="9" />
        <circle cx="55" cy="55" r={r} fill="none" stroke="var(--chart-1)" strokeWidth="9" strokeLinecap="round" strokeDasharray={c} strokeDashoffset={c * (1 - (value ?? 0) / 100)} className="transition-[stroke-dashoffset] duration-700" /></svg>
      <div className="absolute inset-0 grid place-content-center text-center"><b className="text-lg">{value === null ? "–" : `${value}%`}</b><span className="text-xs text-muted-foreground">{label}</span></div>
    </div>
  );
}
