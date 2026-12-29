/** Dashboard numbers and accounts to activate. */
import type { Row } from "@/api";
import { label, rows, schoolDays, STUDENTS, TODAY } from "@/demo/data";
import { roles } from "./base";
import { owed } from "./money";
import { statusOf } from "./results";

export function dashboard(role: string) {
  if (role === "super_admin") return { stats: [{ label: "Schools", value: rows("schools").length, module: "school_profile" }, { label: "Accounts", value: rows("users").length, module: "users" }], tasks: [{ module: "registration", count: registrations().length, text: "accounts to activate" }], attendance: [] };
  const open = rows("invoices").filter((i) => i.status !== "paid"), late = open.filter((i) => i.due_date < TODAY), active = rows("students").filter((s) => s.status === "active").length;
  const rate = (date: string) => { let present = 0; for (let i = 1; i <= STUDENTS; i++) if (["present", "late"].includes(statusOf("student", i, date)!)) present++; return { date, marked: STUDENTS, present }; };
  const trend = schoolDays(14).map(rate), now = trend.at(-1)!;
  const all = [
    { label: "Active students", value: active, module: "students" }, { label: "Active staff", value: rows("staff").filter((s) => s.status === "active").length, module: "staff" },
    { label: "Present today", value: `${((100 * now.present) / now.marked).toFixed(1)}%`, module: "student_attendance" },
    { label: "Fees outstanding", value: open.reduce((t, i) => t + owed(i), 0), money: true, module: "fees" }, { label: "Fees overdue", value: late.reduce((t, i) => t + owed(i), 0), money: true, module: "fees" }];
  const count = (key: string, status: string) => rows(key).filter((r) => r.status === status).length;
  const tasks = [
    { module: "admissions", count: count("applications", "pending"), text: "applications to review" }, { module: "leave", count: count("leave_requests", "pending"), text: "leave requests to decide" }, { module: "results", count: count("exam_papers", "submitted"), text: "mark sheets to approve" },
    { module: "payroll", count: count("payslips", "pending"), text: "payslips to approve" }, { module: "library", count: rows("loans").filter((l) => !l.returned_on && l.due_on < TODAY).length, text: "books overdue" }, { module: "inventory", count: rows("items").filter((i) => i.quantity <= i.reorder_level).length, text: "items to reorder" }].filter((t) => t.count && roles[role][t.module]);
  return { stats: all.filter((s) => roles[role][s.module]), tasks, attendance: roles[role].student_attendance ? trend : [] };
}

export const registrations = () => rows("users").filter((u) => u.status === "pending").map((u, i): Row => ({ ...u, child: u.role === "parent" ? { id: 2 + i, label: label("students", 2 + i) } : null }));
