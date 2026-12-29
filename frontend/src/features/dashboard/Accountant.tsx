/** The accountant's dashboard. */
import { AlertTriangle, CircleDollarSign, FileText, Wallet } from "lucide-react";
import { Grid, Load } from "@/app/kit";
import { showDate, showTime, title, useMoney } from "@/lib/core";
import { MoneyChart } from "./MoneyChart";
import { CountDonut, InvoiceDonut, TONE } from "./counts";
import { Page, Welcome } from "./layout";
import { Latest, Upcoming } from "./lists";
import { OverviewStats, type Overview } from "./overview";

export function Accountant() {
  const money = useMoney();
  return <Page><Welcome about="Fees, payments and payroll." quick={[{ to: "/m/fees", label: "Record payment", icon: CircleDollarSign, module: "payments", action: "create" }, { to: "/m/ledger?new=1", label: "Add entry", icon: Wallet, module: "ledger", action: "create" }, { to: "/m/accounting", label: "Statement", icon: FileText, module: "accounting" }]} />
    <Load<Overview> path="/dashboard">{(d) => <OverviewStats d={d} />}</Load>
    <Grid><MoneyChart /><InvoiceDonut />
      <Latest heading="Recent payments" list="payments" params={{}} icon={CircleDollarSign} to="/m/payments" empty="No payments yet." main={(r) => r._labels?.student_id ?? r.receipt_no} sub={(r) => `${title(r.method)}${r.paid_at ? `, ${showTime(r.paid_at)}` : ""}`} side={(r) => <b className="tabular-nums">{money(r.amount)}</b>} />
      <Latest heading="Unpaid invoices" list="invoices" params={{ status: "unpaid", sort: "due_date" }} icon={AlertTriangle} to="/m/fees" empty="No unpaid invoices." main={(r) => r._labels?.student_id} sub={(r) => `${r.title}, due ${showDate(r.due_date)}`} side={(r) => <b className="tabular-nums">{money(r.amount - r.discount - r.paid)}</b>} />
      <CountDonut heading="Payslips" center="Payslips" list="payslips" field="status" slices={[["pending", "Waiting for approval", TONE.warn], ["approved", "Ready to pay", TONE.b], ["paid", "Paid", TONE.good], ["rejected", "Rejected", TONE.bad]]} /><Upcoming /></Grid></Page>;
}
