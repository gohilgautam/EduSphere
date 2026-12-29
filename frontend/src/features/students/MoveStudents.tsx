/** Promotion, transfer and leaving. */
import { GraduationCap } from "lucide-react";
import { useState } from "react";
import { api, query, type Row } from "@/api";
import { Bar, Pick } from "@/app/bits";
import { Picker, SmartForm } from "@/app/form";
import { Empty, Grid, Load, Panel } from "@/app/kit";
import { Checkbox } from "@/components/ui/checkbox";
import { Label } from "@/components/ui/label";
import { useCan, useRun } from "@/lib/core";

export function MoveStudents() {
  const run = useRun(), can = useCan();
  const [from, setFrom] = useState<number | null>(null);
  const [picked, setPicked] = useState<Set<number>>(new Set());
  if (!can("promotion", "create")) return <Empty>Your role can view movements but not move students.</Empty>;
  return <>
    <Bar><Pick label="From section"><Picker list="sections" value={from} onChange={(id) => { setFrom(id); setPicked(new Set()); }} /></Pick></Bar>
    {!from ? <Empty icon={GraduationCap}>Choose the section students are leaving.</Empty> : (
      <Load<{ items: Row[] }> path={`/r/students${query({ section_id: from, status: "active", size: 200 })}`}>{({ items }) => !items.length ? <Empty>This section has no active students.</Empty> : (
        <Grid>
          <Panel heading="Students" action={<Label className="flex items-center gap-2"><Checkbox checked={picked.size === items.length} onCheckedChange={(v) => setPicked(new Set(v ? items.map((i) => i.id) : []))} />Select all</Label>}>
            <div className="grid gap-1">{items.map((i) => <Label key={i.id} className="flex items-center gap-3 rounded-lg p-2 font-normal hover:bg-muted"><Checkbox checked={picked.has(i.id)} onCheckedChange={() => { const n = new Set(picked); if (!n.delete(i.id)) n.add(i.id); setPicked(n); }} />{i.full_name}<span className="ml-auto text-muted-foreground">{i.admission_no}</span></Label>)}</div></Panel>
          <Panel heading={`${picked.size} selected`}><SmartForm submit="Move students" fields={[
            { name: "kind", label: "Reason", type: "choice", choices: ["promotion", "section change", "transfer", "withdrawal", "graduation"], required: true, default: "promotion" },
            { name: "to_section_id", label: "New section", type: "ref", ref: "sections", help: "Not needed when students are leaving the school" }, { name: "note", label: "Note", type: "string" }]}
            onSubmit={async (v) => { if (await run(() => api.post("/students/move", { ...v, student_ids: [...picked] }), (r) => `${r.moved} students moved`)) setPicked(new Set()); }} /></Panel>
        </Grid>)}</Load>)}
  </>;
}
