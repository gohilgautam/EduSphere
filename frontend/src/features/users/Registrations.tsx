/** People waiting for their account to be activated. */
import { BadgeCheck } from "lucide-react";
import { useState } from "react";
import { api, type Row } from "@/api";
import { SmartForm } from "@/app/form";
import { Act, Empty, Load, Modal, Records, type Column } from "@/app/kit";
import { Button } from "@/components/ui/button";
import { t } from "@/i18n";
import { title, useCan, useMeta, useRun } from "@/lib/core";

export function Registrations() {
  const run = useRun(), can = useCan();
  const { user } = useMeta();
  const [open, setOpen] = useState<Row | null>(null);
  const columns: Column<Row>[] = [{ label: "Name", cell: (r) => <span className="font-semibold">{r.full_name}</span> }, { label: "Username", cell: (r) => r.username }, { label: "Asked to join as", cell: (r) => title(r.role) }, { label: "Child", cell: (r) => r.child ? <span translate="no">{r.child.label}</span> : "–" }, { label: "Contact", cell: (r) => [r.email, r.phone].filter(Boolean).join(", ") || "–" },
    { label: "Actions", actions: true, cell: (r) => <div className="flex justify-end gap-2">{can("registration", "approve") && <Button size="sm" onClick={() => setOpen(r)}>Review</Button>}
      {can("registration", "reject") && <Act size="sm" variant="outline" onClick={() => run(() => api.post(`/registrations/${r.id}/reject`, { role: r.role }), "Registration rejected")}>Reject</Act>}</div> }];
  return <Load<Row[]> path="/registrations">{(rows) => <>
    {rows.length ? <Records rows={rows} columns={columns} keyOf={(r) => r.id} /> : <Empty icon={BadgeCheck}>No accounts are waiting for activation.</Empty>}
    {open && <Modal heading={t(`Activate ${open.full_name}`)} about="Check this person's identity first. Linking a record decides what they can see." onClose={() => setOpen(null)}>
      <SmartForm submit="Activate account" fields={[
        { name: "role", label: "Role", type: "choice", required: true, default: open.role, choices: ["principal", "vice_principal", "accountant", "teacher", "receptionist", "librarian", "transport_manager", "hostel_warden", "parent", "student", ...(user.role === "super_admin" ? ["school_admin"] : [])] },
        ...(["parent", "student"].includes(open.role) ? [{ name: "student_id", label: open.role === "parent" ? "Child" : "Student record", type: "ref" as const, ref: "students", default: open.child?.id, defaultLabel: open.child?.label, help: open.child ? "They gave this child's grade and student ID" : null, source: `/users/${open.id}/records` }] : [{ name: "staff_id", label: "Staff record", type: "ref" as const, ref: "staff", source: `/users/${open.id}/records` }])]}
        onSubmit={async (v) => { if (await run(() => api.post(`/registrations/${open.id}/approve`, v), "Account activated")) setOpen(null); }} /></Modal>}</>}</Load>;
}
