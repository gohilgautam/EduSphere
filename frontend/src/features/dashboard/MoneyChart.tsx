/** Income and expenses over six months. */
import { useQueries } from "@tanstack/react-query";
import { api, query } from "@/api";
import { Bars } from "@/app/charts";
import type { StatementData } from "@/features/accounting/Statement";
import { locale } from "@/i18n";
import { dayKey, useCan, useMeta, useMoney, useYear } from "@/lib/core";

export function MoneyChart({ className }: { className?: string }) {
  const { today } = useMeta();
  const { year, past } = useYear();
  const can = useCan(), money = useMoney();
  const [y, mth] = (past ? year!.end_date : today).split("-").map(Number);
  const months = Array.from({ length: 6 }, (_, i) => { const a = new Date(y, mth - 6 + i, 1), b = new Date(y, mth - 5 + i, 0); return { name: a.toLocaleDateString(locale(), { month: "short" }), start: dayKey(a), end: dayKey(b) }; });
  const allowed = can("accounting");
  const r = useQueries({ queries: months.map((x) => { const path = `/accounting/statement${query({ start: x.start, end: x.end })}`; return { queryKey: [path], queryFn: () => api.get<StatementData>(path), enabled: allowed, staleTime: 60_000 }; }) });
  if (!allowed) return null;
  const data = months.map((x, i) => ({ month: x.name, income: r[i].data?.total_income ?? 0, expense: r[i].data?.total_expense ?? 0 }));
  return <Bars className={className} heading="Income and expenses" about={past ? `Last 6 months of ${year!.name}` : "Last 6 months"} x="month" loading={r.some((x) => x.isPending)} data={data.some((d) => d.income || d.expense) ? data : []} format={(v) => money(v)} axisFormat={(v) => money(v, true)}
    series={[{ key: "income", name: "Income", color: "var(--chart-1)" }, { key: "expense", name: "Expenses", color: "var(--chart-2)" }]} />;
}
