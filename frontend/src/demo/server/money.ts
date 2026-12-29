/** What is owed, and the income statement. */
import type { Row } from "@/api";
import { iso, rows } from "@/demo/data";
import { dress } from "./records";

export const owed = (r: Row) => r.amount - r.discount - r.paid;

export function statement(start: string, end: string) {
  const inside = (d: string) => d >= start && d <= end, sums: Record<string, Record<string, number>> = { income: {}, expense: {} };
  const paid = rows("payments").filter((p) => p.status === "received" && inside(iso(new Date(p.paid_at))));
  sums.income["Student fees"] = paid.reduce((t, p) => t + p.amount, 0);
  for (const e of rows("ledger_entries")) if (inside(e.date)) sums[e.kind][e.category] = (sums[e.kind][e.category] ?? 0) + e.amount;
  const lines = (k: string) => Object.entries(sums[k]).map(([category, amount]) => ({ category, amount })).sort((a, b) => b.amount - a.amount), total = (k: string) => lines(k).reduce((t, l) => t + l.amount, 0);
  return { income: lines("income"), expense: lines("expense"), total_income: total("income"), total_expense: total("expense"), net: total("income") - total("expense"), unreconciled_payments: paid.filter((p) => !p.reconciled).slice(0, 30).map(dress("payments")), unreconciled_entries: rows("ledger_entries").filter((e) => !e.reconciled && inside(e.date)).length };
}
