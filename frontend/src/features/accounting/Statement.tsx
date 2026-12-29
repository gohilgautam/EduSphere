/** Income, expenses and payments to match. */
import { Printer, TrendingDown, TrendingUp, Wallet } from "lucide-react";
import { useState } from "react";
import { api, query, type Row } from "@/api";
import { Bar, Pick } from "@/app/bits";
import { DatePicker } from "@/app/form";
import { Act, Grid, Hint, Load, None, Panel, Records, Stats } from "@/app/kit";
import { Button } from "@/components/ui/button";
import { title, useCan, useMeta, useMoney, useRun } from "@/lib/core";

type Entry = { category: string; amount: number };
export type StatementData = { income: Entry[]; expense: Entry[]; total_income: number; total_expense: number; net: number; unreconciled_payments: Row[]; unreconciled_entries: number };

export function Statement() {
  const { today } = useMeta();
  const money = useMoney(), run = useRun(), can = useCan();
  const [start, setStart] = useState(`${today.slice(0, 8)}01`);
  const [end, setEnd] = useState(today);
  const side = (heading: string, lines: Entry[], total: number) => <Panel heading={heading}><dl className="divide-y">{lines.map((l) => <div key={l.category} className="flex justify-between gap-4 py-2.5"><dt>{l.category}</dt><dd className="tabular-nums">{money(l.amount)}</dd></div>)}
    <div className="flex justify-between py-2.5 font-bold"><dt>Total</dt><dd className="tabular-nums">{money(total)}</dd></div></dl></Panel>;
  return <>
    <Bar><Pick label="From"><DatePicker label="From" value={start} onChange={(d) => d && setStart(d)} /></Pick>
      <Pick label="To"><DatePicker label="To" value={end} onChange={(d) => d && setEnd(d)} /></Pick><Button variant="outline" className="ml-auto" onClick={() => print()}><Printer />Print</Button></Bar>
    <Load<StatementData> path={`/accounting/statement${query({ start, end })}`}>{(d) => <div className="grid gap-5">
      <Stats items={[{ label: "Income", value: d.total_income, format: money, icon: TrendingUp }, { label: "Expenses", value: d.total_expense, format: money, icon: TrendingDown }, { label: "Net for the period", value: d.net, format: money, icon: Wallet }]} />
      <Grid>{side("Income", d.income, d.total_income)}{side("Expenses", d.expense, d.total_expense)}</Grid>
      <Panel heading="Payments to reconcile">
        {d.unreconciled_entries > 0 && <Hint>{d.unreconciled_entries} income and expense entries also need matching. Edit them under Income and expenses.</Hint>}
        {d.unreconciled_payments.length ? <Records rows={d.unreconciled_payments} keyOf={(p) => p.id} columns={[{ label: "Receipt", cell: (p) => p.receipt_no }, { label: "Student", cell: (p) => p._labels?.student_id }, { label: "Method", cell: (p) => title(p.method) }, { label: "Amount", num: true, cell: (p) => money(p.amount) },
          { label: "Actions", actions: true, cell: (p) => can("accounting", "edit") && <Act size="sm" variant="outline" onClick={() => run(() => api.post(`/payments/${p.id}/reconcile`), "Matched")}>Mark as matched</Act> }]} /> : <None>Every payment in this period is matched.</None>}</Panel></div>}</Load>
  </>;
}
