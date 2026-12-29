/** The reports that can be opened, by group. */
import { Building2, CalendarCheck, FileSpreadsheet, GraduationCap, Landmark, LibraryBig, Receipt, ShieldCheck, UserCheck, Wallet, type LucideIcon } from "lucide-react";

/** Reports open the screen that already holds the figures. `list` can also be downloaded as a CSV file. */
export const REPORTS: { group: string; name: string; about: string; icon: LucideIcon; module: string; to: string; list?: string }[] = [
  { group: "Students", name: "Student list", about: "Everyone enrolled, with class and contact details.", icon: GraduationCap, module: "students", to: "/m/students", list: "students" },
  { group: "Students", name: "Student attendance", about: "Daily attendance for every student.", icon: CalendarCheck, module: "student_attendance", to: "/m/student_attendance?tab=student_attendance", list: "student_attendance" },
  { group: "Students", name: "Report cards", about: "Published results, ready to print.", icon: FileSpreadsheet, module: "results", to: "/m/results" },
  { group: "Finance", name: "Income and expense statement", about: "Totals for any period, with payments to match.", icon: Landmark, module: "accounting", to: "/m/accounting" },
  { group: "Finance", name: "Unpaid fees", about: "Invoices with nothing paid yet.", icon: Wallet, module: "fees", to: "/m/fees?tab=invoices&status=unpaid", list: "invoices" },
  { group: "Finance", name: "Payments received", about: "Receipts by date, method and student.", icon: Receipt, module: "payments", to: "/m/payments", list: "payments" },
  { group: "Operations", name: "Staff attendance", about: "Daily attendance for teachers and staff.", icon: UserCheck, module: "staff_attendance", to: "/m/staff_attendance?tab=staff_attendance", list: "staff_attendance" },
  { group: "Operations", name: "Campus comparison", about: "Students, attendance and dues for each branch.", icon: Building2, module: "branches", to: "/m/branches?tab=Compare" },
  { group: "Operations", name: "Library loans", about: "Books on loan, returns and fines.", icon: LibraryBig, module: "library", to: "/m/library?tab=loans", list: "loans" },
  { group: "Operations", name: "Activity log", about: "Who changed what, and when.", icon: ShieldCheck, module: "logs", to: "/m/logs", list: "audit_logs" },
];
