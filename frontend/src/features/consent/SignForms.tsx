/** A parent's consent forms. */
import { FileText } from "lucide-react";
import { useState } from "react";
import { api } from "@/api";
import { SmartForm } from "@/app/form";
import { Empty, Load, Modal, Panel, Status } from "@/app/kit";
import { Button } from "@/components/ui/button";
import { t } from "@/i18n";
import { showDate, title, useMeta, useRun } from "@/lib/core";

type Form = { id: number; title: string; details: string; due_on: string; open: boolean; student_id: number; student: string; answer: string | null; signed_name: string | null };

export function SignForms() {
  const run = useRun(), { user } = useMeta();
  const [form, setForm] = useState<Form | null>(null);
  return <Load<Form[]> path="/consent">{(forms) => !forms.length ? <Empty icon={FileText}>There are no forms to sign.</Empty> : <div className="grid gap-4 lg:grid-cols-2">{forms.map((f) => (
    <Panel key={`${f.id}-${f.student_id}`} heading={<span translate="no">{f.title}</span>} action={f.answer ? <Status value={f.answer === "agreed" ? "approved" : "rejected"}>{title(f.answer)}</Status> : <Status value={f.open ? "pending" : "overdue"}>{f.open ? "Not answered" : "Closed"}</Status>}>
      <p className="text-sm text-muted-foreground"><span translate="no">{f.student}</span>, answer by {showDate(f.due_on)}</p><p className="my-3 whitespace-pre-wrap" translate="no">{f.details}</p>
      {f.open && <Button variant={f.answer ? "outline" : "default"} onClick={() => setForm(f)}>{f.answer ? "Change answer" : "Answer"}</Button>}</Panel>))}
    {form && <Modal heading={form.title} about="Typing your name counts as your signature." onClose={() => setForm(null)}><SmartForm submit="Sign and send" fields={[
      { name: "answer", label: "Your answer", type: "choice", choices: ["agreed", "declined"], names: { agreed: t("I agree"), declined: t("I don't agree") }, required: true, default: form.answer }, { name: "signed_name", label: "Your full name", type: "string", required: true, default: form.signed_name ?? user.name }]}
      onSubmit={async (v) => { if (await run(() => api.post(`/consent/${form.id}/reply`, { ...v, student_id: form.student_id }), "Answer saved")) setForm(null); }} /></Modal>}</div>}</Load>;
}
