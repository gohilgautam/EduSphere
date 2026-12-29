/** Finding a student's report card. */
import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { query, type Row } from "@/api";
import { Bar, Pick } from "@/app/bits";
import { Empty, Load, Records } from "@/app/kit";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { useMeta } from "@/lib/core";

export function ReportCards() {
  const go = useNavigate();
  const { user } = useMeta();
  const [q, setQ] = useState("");
  const table = (rows: { id: number; name: string; number: string; section?: string }[]) => !rows.length ? <Empty>No students to show.</Empty> : (
    <Records rows={rows} keyOf={(r) => r.id} columns={[{ label: "Student", cell: (r) => <span className="font-semibold">{r.name}</span> }, { label: "Admission number", cell: (r) => r.number }, { label: "Section", cell: (r) => r.section ?? "–" },
      { label: "Actions", actions: true, cell: (r) => <div className="flex justify-end gap-2"><Button size="sm" variant="outline" onClick={() => go(`/progress/${r.id}`)}>Progress</Button><Button size="sm" variant="outline" onClick={() => go(`/report/${r.id}`)}>Report card</Button></div> }]} />);
  if (user.role === "parent" || user.role === "student") return <Load<any> path="/portal">{({ children }) => table(children.map((c: any) => ({ id: c.id, name: c.student.name, number: c.student.number, section: c.student.section })))}</Load>;
  return <><Bar><Pick label="Find a student"><Input className="bg-card" type="search" aria-label="Find a student" placeholder="Name or admission number" value={q} onChange={(e) => setQ(e.target.value)} /></Pick></Bar>
    <Load<{ items: Row[] }> path={`/r/students${query({ q, status: "active", size: 50 })}`}>{({ items }) => table(items.map((s) => ({ id: s.id, name: s.full_name, number: s.admission_no, section: s._labels?.section_id })))}</Load></>;
}
