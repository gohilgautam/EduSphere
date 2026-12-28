import { useQuery, useQueryClient } from "@tanstack/react-query";
import { createContext, useContext, useState, type ReactNode } from "react";
import { useNavigate } from "react-router-dom";
import { toast } from "sonner";
import { api, demo, query, type List, type Meta, type Module, type Row } from "@/api";
import { locale, t } from "@/i18n";

export const MetaContext = createContext<Meta>(null!);
export const useMeta = () => useContext(MetaContext);
export const title = (s: string) => (s ? s[0].toUpperCase() + s.slice(1).replace(/_/g, " ") : s);
export const initials = (name: string) =>
  name.split(/\s+/).filter(Boolean).map((w) => w[0]).filter((_, i, all) => i === 0 || i === all.length - 1).join("").toUpperCase();

/** The logo is shown as a picture, so its name shouldn't say "url". */
export const labelOf = (f: { name: string; label: string }) => (f.name === "logo_url" ? "Logo" : f.label);

/** One formatter for each language, made when it is first needed. */
const dates = (options: Intl.DateTimeFormatOptions) => {
  const made: Record<string, Intl.DateTimeFormat> = {};
  return (d: Date) => (made[locale() ?? ""] ??= new Intl.DateTimeFormat(locale(), options)).format(d);
};
const dateOnly = dates({ day: "numeric", month: "short", year: "numeric", timeZone: "UTC" });
const dayMonth = dates({ day: "numeric", month: "short", timeZone: "UTC" });
const dateTime = dates({ day: "numeric", month: "short", year: "numeric", hour: "numeric", minute: "2-digit" });
const utc = (v: string) => new Date(`${v.slice(0, 10)}T00:00:00Z`);
export const showDate = (v: string) => dateOnly(utc(v));
export const showDay = (v: string) => dayMonth(utc(v));
export const showTime = (v: string) => dateTime(new Date(v));
/** Local calendar day as YYYY-MM-DD. */
export const dayKey = (d: Date) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;

export function useMoney() {
  const currency = useMeta().school?.currency ?? "INR";
  return (v: number, compact = false) => {
    try {
      return new Intl.NumberFormat(locale(), { style: "currency", currency, ...(compact ? { notation: "compact", maximumFractionDigits: 1 } : { minimumFractionDigits: v % 1 ? 2 : 0 }) }).format(v);
    } catch { return `${currency} ${v.toFixed(2)}`; }
  };
}
export const useCan = () => {
  const { modules } = useMeta();
  return (key: string, action = "view") => !!modules.find((m) => m.key === key)?.actions.includes(action);
};
export function useListInfo(key: string): { module: Module; list: List } | null {
  for (const module of useMeta().modules) {
    const list = module.lists.find((l) => l.key === key);
    if (list) return { module, list };
  }
  return null;
}

/** Load records from one list. Does nothing when this role can't see the list. */
export function useRows(key: string, params: Record<string, string | number | null> = {}, enabled = true) {
  const allowed = !!useListInfo(key) && enabled;
  const path = `/r/${key}${query(params)}`;
  const r = useQuery({ queryKey: ["list", key, path], queryFn: () => api.get<{ total: number; items: Row[] }>(path), enabled: allowed });
  return { allowed, loading: allowed && r.isPending, error: r.error, total: r.data?.total ?? 0, items: r.data?.items ?? [] };
}

/** Every record in a list, for totals and charts. The server sends at most 200 at a time, so this asks for each page. */
export function useAllRows(key: string, params: Record<string, string | number | null> = {}) {
  const allowed = !!useListInfo(key);
  const page = (n: number) => api.get<{ total: number; items: Row[] }>(`/r/${key}${query({ ...params, size: 200, page: n })}`);
  const r = useQuery({ queryKey: ["list", key, "all", query(params)], enabled: allowed, queryFn: async () => {
    const first = await page(1), items = [...first.items];
    for (let n = 2; items.length < first.total; n++) { const next = (await page(n)).items; if (!next.length) break; items.push(...next); }
    return { total: first.total, items };
  } });
  return { allowed, loading: allowed && r.isPending, total: r.data?.total ?? 0, items: r.data?.items ?? [] };
}

/** Run a change: report the result, refresh every list, and return whether it worked. */
export function useRun() {
  const client = useQueryClient();
  return async (work: () => Promise<unknown>, done?: string | ((r: any) => string)) => {
    try {
      const result = await work();
      if (done) toast.success(t(typeof done === "string" ? done : done(result)));
      await client.invalidateQueries();
      return true;
    } catch (e) {
      toast.error(t((e as Error).message));
      return false;
    }
  };
}

/** The academic year chosen at the top of the page. Lists with dates and the money charts follow it. */
type Year = { years: Row[]; year: Row | null; past: boolean; choose: (id: string) => void };
const YearContext = createContext<Year>({ years: [], year: null, past: false, choose: () => {} });
export const useYear = () => useContext(YearContext);
export function YearProvider({ children }: { children: ReactNode }) {
  const { items } = useRows("academic_years", { size: 20, sort: "-start_date" });
  const [id, choose] = useState("");
  const now = items.find((y) => y.is_active) ?? items[0] ?? null, year = items.find((y) => String(y.id) === id) ?? now;
  return <YearContext value={{ years: items, year, past: !!year && year !== now, choose }}>{children}</YearContext>;
}

/** Enter or leave demo mode without reloading, so changes made as one role are there for the next. */
export function useDemo() {
  const client = useQueryClient(), go = useNavigate();
  const move = (to: string) => { go(to); void client.resetQueries(); };
  return { role: demo.role(), enter: (role: string) => { demo.start(role); move("/dashboard"); }, leave: () => { demo.stop(); move("/"); } };
}
