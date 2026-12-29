/** Entering marks for one paper. */
import { useState } from "react";
import { api, type Row } from "@/api";
import { Act, Load, Records, Status } from "@/app/kit";
import { Checkbox } from "@/components/ui/checkbox";
import { Input } from "@/components/ui/input";
import type { Person } from "@/features/attendance/RollCall";
import { useCan, useRun } from "@/lib/core";

type Sheet = { paper: Row; students: (Person & { marks: number | null; absent: boolean; remark: string | null })[] };
export const MarkSheet = ({ paperId }: { paperId: number }) => <Load<Sheet> path={`/papers/${paperId}/marks`}>{(s) => <MarkRows key={s.paper.status} sheet={s} />}</Load>;

function MarkRows({ sheet: { paper, students } }: { sheet: Sheet }) {
  const run = useRun(), can = useCan();
  const [rows, setRows] = useState(students);
  const open = can("results", "edit") && ["draft", "rejected"].includes(paper.status);
  const set = (id: number, change: Partial<Sheet["students"][0]>) => setRows(rows.map((r) => (r.id === id ? { ...r, ...change } : r)));
  const save = (submit: boolean) => run(() => api.put(`/papers/${paper.id}/marks`, { submit, entries: rows.map(({ id, marks, absent, remark }) => ({ id, marks, absent, remark })) }), submit ? "Sent for approval" : "Marks saved");
  return <div>
    <p className="mb-4 flex items-center gap-3 text-sm text-muted-foreground"><Status value={paper.status} />Maximum {paper.max_marks}, pass {paper.pass_marks}</p>
    <Records rows={rows} keyOf={(r) => r.id} columns={[
      { label: "Student", cell: (r) => <span className="font-semibold">{r.name}</span> },
      { label: "Marks", cell: (r) => <Input type="number" className="w-24" min={0} max={paper.max_marks} step={0.5} aria-label={`Marks for ${r.name}`} disabled={!open || r.absent} value={r.absent ? "" : r.marks ?? ""} onChange={(e) => set(r.id, { marks: e.target.value === "" ? null : Number(e.target.value) })} /> },
      { label: "Absent", cell: (r) => <Checkbox aria-label={`${r.name} was absent`} disabled={!open} checked={r.absent} onCheckedChange={(v) => set(r.id, { absent: !!v })} /> },
      { label: "Remark", cell: (r) => <Input aria-label={`Remark for ${r.name}`} disabled={!open} maxLength={200} value={r.remark ?? ""} onChange={(e) => set(r.id, { remark: e.target.value || null })} /> }]} />
    {open && <footer className="mt-4 flex justify-end gap-2"><Act variant="outline" onClick={() => save(false)}>Save draft</Act><Act onClick={() => save(true)}>Submit for approval</Act></footer>}
  </div>;
}
