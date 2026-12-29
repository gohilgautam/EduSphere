/** What each role may do. */
import { useState } from "react";
import { api } from "@/api";
import { Bar, Pick } from "@/app/bits";
import { Choice } from "@/app/form";
import { Empty, Hint, Load } from "@/app/kit";
import { Checkbox } from "@/components/ui/checkbox";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { title, useCan, useMeta, useRun } from "@/lib/core";

export function Permissions() {
  type Data = { actions: Record<string, string>; modules: { key: string; title: string; area: string }[]; grid: Record<string, Record<string, string>> };
  const run = useRun(), can = useCan();
  const { user, school } = useMeta();
  const [role, setRole] = useState("teacher");
  if (!school) return <Empty>Choose a school at the top of the page to see its permissions.</Empty>;
  const open = can("rbac", "manage permissions") && role !== user.role && (role !== "school_admin" || user.role === "super_admin");
  return <Load<Data> path="/permissions">{(d) => <>
    <Bar><Pick label="Role"><Choice label="Role" value={role} onChange={setRole} options={Object.keys(d.grid)} /></Pick>{!open && <span className="pb-2 text-sm text-muted-foreground">You can view this role but not change it.</span>}</Bar>
    <Hint>These set what a role can do. Teachers, parents, students and wardens still see only the people assigned to them.</Hint>
    <div className="soft overflow-x-auto rounded-2xl border bg-card"><Table><TableHeader className="bg-muted/70"><TableRow><TableHead className="px-4">Module</TableHead>{Object.values(d.actions).map((a) => <TableHead key={a} className="text-center">{title(a)}</TableHead>)}</TableRow></TableHeader>
      <TableBody>{d.modules.map((m) => <TableRow key={m.key}><TableHead scope="row" className="sticky left-0 bg-card px-4 max-sm:whitespace-normal">{m.title}</TableHead>{Object.entries(d.actions).map(([k, a]) => {
        const has = d.grid[role][m.key].includes(k);
        return <TableCell key={k} className="text-center"><Checkbox checked={has} disabled={!open} aria-label={`${title(role)}: ${a} ${m.title}`} onCheckedChange={() => run(() => api.put("/permissions", { role, module: m.key, actions: has ? d.grid[role][m.key].replace(k, "") : d.grid[role][m.key] + k }), "Permission saved")} /></TableCell>;
      })}</TableRow>)}</TableBody></Table></div></>}</Load>;
}
