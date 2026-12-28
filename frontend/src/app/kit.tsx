/** Shared building blocks used on every page. */
import { useQuery } from "@tanstack/react-query";
import { animate, motion } from "framer-motion";
import { Inbox, Loader2, RotateCw, type LucideIcon } from "lucide-react";
import { useEffect, useRef, useState, type ComponentProps, type ReactNode } from "react";
import { Link } from "react-router-dom";
import { api, type Field, type Row } from "@/api";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { Skeleton } from "@/components/ui/skeleton";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { locale } from "@/i18n";
import { initials, showDate, showTime, title, useMoney, useRun } from "@/lib/core";
import { useCalm } from "@/lib/prefs";
import { cn } from "@/lib/utils";

export const Logo = ({ className }: { className?: string }) => (
  <span className={cn("flex items-center gap-2.5 text-lg font-semibold tracking-tight", className)}><img src="/icon.svg" alt="" className="size-8" /><span>EduSphere</span></span>
);

export function PageHeader({ icon: Icon, heading, about, children }: { icon?: LucideIcon; heading: string; about?: string; children?: ReactNode }) {
  return (
    <header className="mb-5 flex flex-wrap items-center gap-x-4 gap-y-3">
      {Icon && <span className="grid size-11 shrink-0 place-items-center rounded-xl border bg-card text-link max-sm:hidden"><Icon className="size-5" aria-hidden /></span>}
      <div className="min-w-0 flex-1"><h1 className="text-xl font-semibold sm:text-2xl">{heading}</h1>{about && <p className="mt-0.5 text-sm text-muted-foreground">{about}</p>}</div>
      {children}
    </header>
  );
}

const TINTS = ["bg-blue-600/10 text-blue-800 dark:text-blue-200", "bg-emerald-600/12 text-emerald-800 dark:text-emerald-200", "bg-amber-600/14 text-amber-900 dark:text-amber-200", "bg-slate-500/14 text-slate-700 dark:text-slate-200", "bg-rose-600/10 text-rose-800 dark:text-rose-200"];
/** A portrait when there is one, otherwise the person's initials. */
export function Avatar({ name, photo, className }: { name: string; photo?: string | null; className?: string }) {
  const look = cn("size-9 shrink-0 rounded-full text-xs", className);
  if (photo) return <img src={photo} alt="" className={cn(look, "object-cover")} />;
  return <span aria-hidden className={cn(look, "grid place-items-center font-semibold", TINTS[[...name].reduce((t, c) => t + c.charCodeAt(0), 0) % TINTS.length])}>{initials(name)}</span>;
}

export function Panel({ heading, action, children, className }: { heading?: ReactNode; action?: ReactNode; children: ReactNode; className?: string }) {
  return (
    <section className={cn("soft min-w-0 rounded-2xl border bg-card p-5", className)}>
      {(heading || action) && <div className="mb-4 flex items-center justify-between gap-3"><h2 className="font-semibold">{heading}</h2>{action}</div>}
      {children}
    </section>
  );
}
export const Grid = ({ children, className }: { children: ReactNode; className?: string }) => (
  <div className={cn("grid gap-5 lg:grid-cols-2 lg:[&>*:last-child:nth-child(odd)]:col-span-2", className)}>{children}</div>
);
export const More = ({ to, children = "View all" }: { to: string; children?: ReactNode }) => (
  <Link to={to} className="shrink-0 rounded text-sm font-medium text-link hover:underline">{children}</Link>
);

export function Empty({ children, icon: Icon = Inbox, action }: { children: ReactNode; icon?: LucideIcon; action?: ReactNode }) {
  return (
    <div className="flex flex-col items-center gap-3 rounded-2xl border border-dashed px-6 py-10 text-center text-muted-foreground">
      <span className="grid size-12 place-items-center rounded-2xl bg-secondary text-secondary-foreground"><Icon className="size-6" aria-hidden /></span>
      <p className="max-w-prose">{children}</p>{action}
    </div>
  );
}
export const None = ({ children }: { children: ReactNode }) => <p className="py-3 text-sm text-muted-foreground">{children}</p>;
export const Loading = ({ rows = 4 }: { rows?: number }) => (
  <div className="grid gap-3" aria-busy="true" aria-label="Loading">{Array.from({ length: rows }, (_, i) => <Skeleton key={i} className="h-12 rounded-xl" />)}</div>
);

export function Load<T>({ path, children, rows }: { path: string; children: (data: T) => ReactNode; rows?: number }) {
  const { data, error, refetch } = useQuery<T>({ queryKey: [path], queryFn: () => api.get<T>(path) });
  if (error) return <Empty action={<Button variant="outline" onClick={() => refetch()}><RotateCw />Try again</Button>}>{error.message}</Empty>;
  if (data === undefined) return <Loading rows={rows} />;
  return <>{children(data)}</>;
}

/** A button that shows progress and can't be pressed twice while it works. */
export function Act({ onClick, children, ...rest }: Omit<ComponentProps<typeof Button>, "onClick"> & { onClick: () => unknown }) {
  const [busy, setBusy] = useState(false);
  return (
    <Button type="button" {...rest} disabled={busy || rest.disabled} onClick={async () => { setBusy(true); try { await onClick(); } finally { setBusy(false); } }}>
      {busy && <Loader2 className="animate-spin" aria-hidden />}{children}
    </Button>
  );
}

export function Modal({ heading, about, onClose, children, wide }: { heading: string; about?: string; onClose: () => void; children: ReactNode; wide?: boolean }) {
  return (
    <Dialog open onOpenChange={(o) => !o && onClose()}>
      <DialogContent className={cn("max-h-[92dvh] overflow-y-auto rounded-2xl", wide ? "sm:max-w-4xl" : "sm:max-w-xl")} {...(about ? {} : { "aria-describedby": undefined })}>
        <DialogHeader><DialogTitle className="pr-6 text-xl">{heading}</DialogTitle>{about && <DialogDescription>{about}</DialogDescription>}</DialogHeader>
        {children}
      </DialogContent>
    </Dialog>
  );
}

const TONES: Record<string, string> = {
  good: "active approved published paid present received enrolled good sent income", warn: "pending submitted late started unpaid draft excused leave needs_repair in_repair part_paid on_leave",
  bad: "rejected absent disabled overdue failed withdrawn locked expense",
};
const LOOK: Record<string, string> = {
  good: "bg-emerald-500/12 text-good", warn: "bg-amber-500/15 text-warn", bad: "bg-red-500/12 text-bad", plain: "bg-muted text-muted-foreground",
};
export function Status({ value, children }: { value: string; children?: ReactNode }) {
  const tone = Object.keys(TONES).find((t) => TONES[t].split(" ").includes(value.replace(/ /g, "_"))) ?? "plain";
  return <span className={cn("inline-flex items-center gap-1.5 rounded-md px-2 py-0.5 text-xs font-medium whitespace-nowrap", LOOK[tone])}><i className="size-1.5 rounded-full bg-current" />{children ?? title(value)}</span>;
}

/** A school logo, or a dash when the image can't be loaded. */
export function LogoImage({ src }: { src: string }) {
  const [failed, setFailed] = useState("");
  if (failed === src) return <span className="text-muted-foreground">–</span>;
  return <img src={src} alt="School logo" onError={() => setFailed(src)} className="inline-block size-10 rounded-lg border bg-white object-contain" />;
}

export function Value({ field, row }: { field: Field; row: Row }) {
  const money = useMoney();
  const run = useRun();
  const v = row[field.name];
  if (v === null || v === undefined || v === "") return <span className="text-muted-foreground">–</span>;
  if (field.type === "file") return <Act variant="link" className="h-auto p-0" onClick={() => run(() => api.save("GET", `/files/${v}`, "file"))}>{row._labels?.[field.name] ?? "Download"}</Act>;
  if (field.type === "ref") return <>{row._labels?.[field.name] ?? `#${v}`}</>;
  if (field.type === "bool") return <>{v ? "Yes" : "No"}</>;
  if (field.type === "date") return <>{showDate(v)}</>;
  if (field.type === "datetime") return <>{showTime(v)}</>;
  if (field.type === "time") return <>{v.slice(0, 5)}</>;
  if (field.type === "choice") return ["status", "condition"].includes(field.name) ? <Status value={v} /> : <>{title(v)}</>;
  if (field.type === "decimal" && !/marks|latitude|longitude|speed/.test(field.name)) return <>{money(v)}</>;
  if (field.type === "json") return <code className="text-xs break-all">{JSON.stringify(v)}</code>;
  if (field.name === "logo_url") return <LogoImage src={v} />;
  if (field.name === "link" && /^https?:\/\//.test(v)) return <a className="text-link underline" href={v} target="_blank" rel="noreferrer">Open link</a>;
  return <span className="break-words" translate="no">{String(v)}</span>;
}

export type Column<T> = { label: string; cell: (row: T) => ReactNode; num?: boolean; head?: ReactNode; actions?: boolean };
/** Keeps row buttons in view when a wide table scrolls sideways. */
const STICK = "sticky right-0 bg-card empty:p-0";
/** A table on wide screens and a stack of cards on phones. */
export function Records<T>({ columns, rows, keyOf, busy }: { columns: Column<T>[]; rows: T[]; keyOf: (row: T) => string | number; busy?: boolean }) {
  return (
    <div className={cn("transition-opacity", busy && "opacity-60")} aria-busy={busy}>
      <div className="soft hidden overflow-hidden rounded-2xl border bg-card md:block">
        <Table>
          <TableHeader className="bg-muted/70"><TableRow className="hover:bg-transparent">{columns.map((c) => (
            <TableHead key={c.label} className={cn("h-11 px-4 text-[13px] font-semibold text-muted-foreground", c.num && "text-right", c.actions && STICK, c.actions && "bg-muted")}>{c.head ?? (c.actions ? <span className="sr-only">{c.label}</span> : c.label)}</TableHead>))}</TableRow></TableHeader>
          <TableBody>{rows.map((r) => (
            <TableRow key={keyOf(r)}>{columns.map((c) => <TableCell key={c.label} className={cn("px-4 py-2.5", c.num && "text-right tabular-nums", c.actions && cn("text-right", STICK))}>{c.cell(r)}</TableCell>)}</TableRow>))}</TableBody>
        </Table>
      </div>
      <ul className="grid gap-3 md:hidden">{rows.map((r) => (
        <li key={keyOf(r)} className="soft rounded-2xl border bg-card p-4">
          {columns.map((c, i) => c.actions ? <div key={c.label} className="mt-3 flex flex-wrap justify-end gap-2 empty:hidden">{c.cell(r)}</div>
            : <div key={c.label} className={cn("flex items-center justify-between gap-4 py-1 text-sm", i === 0 && "pb-2 text-base font-semibold")}>
                <span className={cn("shrink-0 text-muted-foreground", i === 0 && "sr-only")}>{c.label}</span><span className="min-w-0 text-right">{c.cell(r)}</span></div>)}
        </li>))}</ul>
    </div>
  );
}

export function CountUp({ value, format = (v) => Math.round(v).toLocaleString(locale()) }: { value: number; format?: (v: number) => string }) {
  const calm = useCalm();
  const [shown, setShown] = useState(calm ? value : 0);
  const from = useRef(shown);
  useEffect(() => {
    if (calm) { setShown(value); return; }
    const run = animate(from.current, value, { duration: 0.9, ease: "easeOut", onUpdate: (v) => { from.current = v; setShown(v); } });
    return () => run.stop();
  }, [value, calm]);
  return <span aria-label={format(value)}><span aria-hidden>{format(shown)}</span></span>;
}

export type StatItem = { label: string; value: number | string | null; icon: LucideIcon; format?: (v: number) => string; to?: string; note?: ReactNode };
export function Stats({ items, loading }: { items: StatItem[]; loading?: boolean }) {
  return (
    <div className="grid grid-cols-2 gap-3 sm:gap-4 md:grid-cols-[repeat(auto-fit,minmax(170px,1fr))]">
      {items.map((s, i) => {
        const body = <>
          <span className="flex items-start justify-between gap-2"><span className="text-sm font-medium text-muted-foreground">{s.label}</span>
            <span className={cn("grid size-9 shrink-0 place-items-center rounded-lg max-sm:hidden", i % 2 ? "bg-emerald-600/10 text-good" : "bg-blue-600/10 text-info")}><s.icon className="size-[18px]" aria-hidden /></span></span>
          {loading ? <Skeleton className="mt-1 h-8 w-20" /> : <strong className="mt-1 block text-xl font-semibold tracking-tight tabular-nums sm:text-[1.65rem] sm:leading-9">{typeof s.value === "number" ? <CountUp value={s.value} format={s.format} /> : s.value ?? "–"}</strong>}
          {s.note && <span className="mt-1 block text-xs text-muted-foreground">{s.note}</span>}</>;
        const look = "soft block h-full rounded-xl border bg-card p-4";
        return (
          <motion.div key={s.label} initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: i * 0.04 }}>
            {s.to ? <Link to={s.to} className={cn(look, "lift focus-visible:ring-3 focus-visible:ring-ring/50 focus-visible:outline-none")}>{body}</Link> : <div className={look}>{body}</div>}
          </motion.div>);
      })}
    </div>
  );
}

export const Rows = ({ children }: { children: ReactNode }) => <ul className="divide-y">{children}</ul>;
export const Line = ({ main, sub, children, icon: Icon }: { main: ReactNode; sub?: ReactNode; children?: ReactNode; icon?: LucideIcon }) => (
  <li className="flex items-center gap-3 py-3 first:pt-0 last:pb-0">
    {Icon && <span className="grid size-9 shrink-0 place-items-center rounded-xl bg-secondary text-secondary-foreground"><Icon className="size-4" aria-hidden /></span>}
    <span className="min-w-0 flex-1"><span className="block font-medium break-words">{main}</span>{sub && <span className="block text-sm text-muted-foreground">{sub}</span>}</span>
    <span className="flex shrink-0 items-center gap-2">{children}</span>
  </li>
);
export const Facts = ({ items }: { items: [string, ReactNode][] }) => (
  <dl className="divide-y">{items.map(([k, v]) => <div key={k} className="grid grid-cols-[minmax(7rem,2fr)_3fr] gap-4 py-2.5"><dt className="text-muted-foreground">{k}</dt><dd className="min-w-0 wrap-anywhere min-w-0 break-words">{v}</dd></div>)}</dl>
);
export const Hint = ({ children }: { children: ReactNode }) => <p className="mb-4 max-w-[75ch] text-sm text-muted-foreground">{children}</p>;
