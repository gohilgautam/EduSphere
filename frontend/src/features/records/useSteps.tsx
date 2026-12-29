/** The buttons that move one record along, such as Approve, Enroll or Record payment. */
import type { ReactNode } from "react";
import { useNavigate } from "react-router-dom";
import { api, type List, type Module, type Row } from "@/api";
import type { FormField } from "@/app/form";
import { Act } from "@/app/kit";
import { Input } from "@/components/ui/input";
import { FormReplies } from "@/features/consent/FormReplies";
import { payOnline } from "@/features/payments/payOnline";
import { ChooseQuestions } from "@/features/quizzes/ChooseQuestions";
import { QuizScores } from "@/features/quizzes/QuizScores";
import { MarkSheet } from "@/features/results/MarkSheet";
import { t } from "@/i18n";
import { useMeta, useRun } from "@/lib/core";

export type Ask = { heading: string; submit: string; fields: FormField[]; send: (v: any) => Promise<unknown>; done: string | ((r: any) => string) };
type StepButton = { label: string; act: () => unknown };

const PAY: FormField[] = [
  { name: "amount", label: "Amount", type: "decimal", required: true },
  { name: "method", label: "Method", type: "choice", choices: ["cash", "cheque", "bank transfer", "upi", "card"], required: true, default: "cash" },
  { name: "reference", label: "Reference", type: "string" },
];

/** Workflow steps that apply to one record. */
export function useSteps(module: Module, ask: (a: Ask) => void, show: (heading: string, body: ReactNode) => void, close: () => void) {
  const { user, online_payments, modules } = useMeta();
  const run = useRun();
  const go = useNavigate();
  const can = (action: string, key = module.key) => !!modules.find((m) => m.key === key)?.actions.includes(action);
  const family = user.role === "student" || user.role === "parent";
  const post = (label: string, path: string, done: string | ((r: any) => string), body?: unknown): StepButton => ({ label, act: () => run(() => api.post(path, body), done) });

  return (list: List, r: Row): StepButton[] => {
    const steps: StepButton[] = [];
    const add = (when: unknown, step: StepButton) => { if (when) steps.push(step); };
    switch (list.key) {
      case "users":
        if (!can("edit") || r.id === user.id || (user.role !== "super_admin" && ["super_admin", "school_admin"].includes(r.role))) break;
        add(true, { label: "Set password", act: () => ask({ heading: `Set a password for ${r.full_name}`, submit: "Set password",
          done: `Password changed. Give it to ${r.full_name} privately.`, send: (v) => api.put(`/users/${r.id}/password`, v),
          fields: [{ name: "password", label: "New password", type: "password", required: true, min: 10, help: "At least 10 characters. They are signed out on every device." }] }) });
        add(r.status === "active", { label: "Create password link", act: () => run(async () => {
          const { link } = await api.post<{ link: string }>(`/users/${r.id}/reset-link`);
          show("Password link", <div className="grid gap-4"><p>Send this to {r.full_name}. It works once and expires in 24 hours.</p>
            <Input readOnly value={link} aria-label="Link" onFocus={(e) => e.target.select()} />
            <Act className="justify-self-end" onClick={() => run(() => navigator.clipboard.writeText(link), "Link copied")}>Copy link</Act></div>);
        }) });
        add(r.role !== "super_admin", { label: r.role === "parent" ? "Link child" : "Link record", act: () => ask({ heading: t(`Link ${r.full_name}`), submit: "Link", done: "Account linked",
          fields: [{ name: "record_id", label: r.role === "parent" ? "Child" : r.role === "student" ? "Student record" : "Staff record", type: "ref", ref: "records", source: `/users/${r.id}/records`, required: true, help: "This decides what they can see. Only records without a login are listed." }],
          send: (v) => api.post(`/users/${r.id}/link`, v) }) });
        add(r.status === "active", post("Disable account", `/users/${r.id}/disable`, "Account disabled"));
        add(r.status === "disabled", post("Enable account", `/users/${r.id}/enable`, "Account enabled"));
        break;
      case "applications":
        add(can("create") && r.status === "approved", { label: "Enroll", act: () => ask({ heading: t(`Enroll ${r.applicant_name}`), submit: "Enroll student", done: "Student enrolled",
          fields: [{ name: "admission_no", label: "Admission number", type: "string", required: true }, { name: "section_id", label: "Section", type: "ref", ref: "sections", required: true }],
          send: (v) => api.post(`/applications/${r.id}/enroll`, v) }) });
        break;
      case "students": add(can("view", "results"), { label: "Report card", act: () => go(`/report/${r.id}`) }); break;
      case "exam_papers":
        add(!family && (can("edit", "results") || can("approve")), { label: "Marks", act: () => show(r.title, <MarkSheet paperId={r.id} />) });
        add(!family && can("create", "quizzes"), { label: "Questions", act: () => show(r.title, <ChooseQuestions kind="papers" id={r.id} done={close} />) });
        add(can("approve", "results") && r.status === "approved", post("Publish", `/papers/${r.id}/publish`, "Results published"));
        break;
      case "assignments":
        add(!family && can("create"), { label: "Use again", act: () => ask({ heading: r.title, submit: "Set homework", done: "Homework set", send: (v) => api.post(`/assignments/${r.id}/copy`, v),
          fields: [{ name: "section_id", label: "Section", type: "ref", ref: "sections", required: true }, { name: "due_at", label: "Due at", type: "datetime", required: true }] }) });
        add(user.role === "student", { label: "Hand in", act: () => ask({ heading: r.title, submit: "Hand in", done: "Work handed in",
          fields: [{ name: "answer", label: "Answer", type: "text" }, { name: "file_id", label: "File", type: "file" }], send: (v) => api.post(`/assignments/${r.id}/submit`, v) }) });
        break;
      case "submissions":
        add(can("edit"), { label: "Mark", act: () => ask({ heading: t(`Mark ${r._labels?.student_id ?? "work"}`), submit: "Save marks", done: "Marks saved",
          fields: [{ name: "marks", label: "Marks", type: "decimal", default: r.marks }, { name: "feedback", label: "Feedback", type: "text", default: r.feedback }], send: (v) => api.post(`/submissions/${r.id}/grade`, v) }) });
        break;
      case "payslips":
        add(can("edit") && r.status === "approved", post("Mark as paid", `/payslips/${r.id}/pay`, "Marked as paid"));
        add(true, { label: "Print", act: () => go(`/print/payslips/${r.id}`) });
        break;
      case "fee_structures":
        add(can("create"), post("Bill class", `/fee-structures/${r.id}/bill`, (x) => x.created ? `${x.created} invoices created` : "Every student already has this invoice"));
        break;
      case "invoices":
        if (r.status === "paid") break;
        add(!family && can("create", "payments"), { label: "Record payment", act: () => ask({ heading: `Payment for ${r._labels?.student_id ?? r.title}`,
          submit: "Record payment", done: (x) => `Receipt ${x.receipt_no} created`, send: (v) => api.post(`/invoices/${r.id}/pay`, v),
          fields: PAY.map((f) => f.name === "amount" ? { ...f, default: Math.round((r.amount - r.discount - r.paid) * 100) / 100 } : f) }) });
        add(family && online_payments && can("create", "payments"), { label: "Pay online", act: () => run(() => payOnline(r.id), (x) => `Paid. Receipt ${x.receipt_no}`) });
        break;
      case "payments":
        add(r.status === "received" && can("print"), { label: "Receipt", act: () => go(`/print/payments/${r.id}`) });
        add(r.status === "started", post("Check payment", `/payments/${r.id}/confirm`, (x) => `Paid. Receipt ${x.receipt_no}`, {}));
        break;
      case "certificates": add(can("print"), { label: "Print", act: () => go(`/print/certificates/${r.id}`) }); break;
      case "loans":
        add(can("edit") && !r.returned_on, post("Return book", `/loans/${r.id}/return`, (x) => x.fine ? `Returned ${x.days_late} days late. Fine: ${x.fine}` : "Book returned"));
        break;
      case "books": add(user.role === "student", post("Reserve", "/r/book_reservations", "Reserved. You'll get a message when it is ready", { book_id: r.id })); break;
      case "book_reservations": add(["waiting", "ready"].includes(r.status) && (user.role === "student" || can("edit")), post("Cancel reservation", `/reservations/${r.id}/cancel`, "Reservation cancelled")); break;
      case "meeting_slots": add(!family && can("edit") && r.student_id, post("Cancel booking", `/meetings/${r.id}/cancel`, "Booking cancelled")); break;
      case "consent_forms": add(!family, { label: "Replies", act: () => show(r.title, <FormReplies id={r.id} />) }); break;
      case "complaints":
        add(!family && can("edit"), { label: "Reply", act: () => ask({ heading: r.subject, submit: "Send reply", done: "Reply sent", send: (v) => api.post(`/complaints/${r.id}/answer`, v),
          fields: [{ name: "status", label: "Status", type: "choice", choices: ["open", "in progress", "resolved"], required: true, default: r.status }, { name: "reply", label: "Reply", type: "text", default: r.reply }] }) });
        break;
      case "doubts":
        add(!family && can("edit"), { label: "Answer", act: () => ask({ heading: r.question, submit: "Send answer", done: "Answer sent", send: (v) => api.post(`/doubts/${r.id}/answer`, v),
          fields: [{ name: "answer", label: "Answer", type: "text", required: true, default: r.answer }] }) });
        break;
      case "quizzes":
        add(r.status === "draft" && can("create"), { label: "Questions", act: () => show(r.title, <ChooseQuestions kind="quizzes" id={r.id} done={close} />) });
        add(r.status === "draft" && can("edit"), post("Publish", `/quizzes/${r.id}/publish`, "Quiz published"));
        add(r.status === "published", { label: "Results", act: () => show(r.title, <QuizScores id={r.id} />) });
        break;
      case "visitors": add(can("edit") && !r.departed_at, post("Sign out visitor", `/visitors/${r.id}/sign-out`, "Visitor signed out")); break;
      case "hostel_allocations": add(can("edit") && !r.end_date, post("End stay", `/hostel-allocations/${r.id}/end`, "Stay ended")); break;
    }
    return steps;
  };
}
