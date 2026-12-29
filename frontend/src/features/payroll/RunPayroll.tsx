/** Making payslips for a month. */
import { api } from "@/api";
import { SmartForm } from "@/app/form";
import { Hint, Panel } from "@/app/kit";
import { useMeta, useRun } from "@/lib/core";

export function RunPayroll() {
  const run = useRun();
  const { today } = useMeta();
  return <Panel className="max-w-xl" heading="Create payslips"><Hint>Makes a payslip for each staff member with a salary, less any approved unpaid leave. Payslips then wait for approval.</Hint>
    <SmartForm submit="Create payslips" fields={[{ name: "month", label: "Month", type: "string", required: true, default: today.slice(0, 7), help: "Year and month, for example 2026-04" }]}
      onSubmit={(v) => run(() => api.post("/payroll/run", v), (r) => r.created ? `${r.created} payslips created` : "Everyone already has a payslip for this month")} /></Panel>;
}
