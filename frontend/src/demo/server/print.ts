/** Printed documents. */
import { byId, label } from "@/demo/data";
import { stop } from "./base";
import { owed } from "./money";

export function print(kind: string, id: number) {
  const r = byId(kind, id) ?? stop("Not found.", 404), s = byId("schools", 1)!, money = (n: number) => `INR ${n.toLocaleString("en-IN", { minimumFractionDigits: 2 })}`, long = (d: string) => new Date(d).toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric" });
  const school = { name: s.name, motto: s.motto, address: s.address, phone: s.phone, email: s.email, logo_url: null, currency: "INR" }, base = { school, body: null as string | null, layout: "page" };
  if (kind === "payments") { const st = byId("students", r.student_id)!, inv = byId("invoices", r.invoice_id)!; return { ...base, title: "Fee receipt", number: r.receipt_no, fields: [["Student", st.full_name], ["Admission number", st.admission_no], ["For", inv.title], ["Amount received", money(r.amount)], ["Method", r.method], ["Reference", r.reference ?? "None"], ["Date", long(r.paid_at)], ["Balance on this invoice", money(owed(inv))]] }; }
  if (kind === "payslips") return { ...base, title: `Payslip for ${r.month}`, number: null, fields: [["Name", label("staff", r.staff_id)], ["Basic pay", money(r.basic)], ["Allowances", money(r.allowances)], ["Deductions", money(r.deductions)], ["Net pay", money(r.net)], ["Status", r.status]] };
  const st = byId("students", r.student_id)!; const idCard = r.kind === "id card";
  return { ...base, layout: idCard ? "card" : "page", title: idCard ? "Student ID card" : r.kind.replace(/^./, (c: string) => c.toUpperCase()), number: r.serial_no, body: idCard ? null : `This is to certify that ${st.full_name}, admission number ${st.admission_no}, is a student of ${label("sections", st.section_id)} at ${s.name}.`, fields: [["Name", st.full_name], ["Admission number", st.admission_no], ["Class", label("sections", st.section_id)], ["Date of birth", long(st.date_of_birth)], ["Issued", long(r.issued_on)]] };
}
