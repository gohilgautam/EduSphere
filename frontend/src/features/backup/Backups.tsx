/** Making and testing backups. */
import { Download, Upload } from "lucide-react";
import { useRef, useState } from "react";
import { api } from "@/api";
import { Act, Grid, Hint, Panel } from "@/app/kit";
import { Button } from "@/components/ui/button";
import { showTime, useRun } from "@/lib/core";

export function Backups() {
  const run = useRun();
  const file = useRef<HTMLInputElement>(null);
  const [result, setResult] = useState<any>(null);
  return <Grid>
    <Panel heading="Create a backup"><Hint>Downloads one encrypted file with every school's records. Only this server's key can open it, so keep a copy of that key too.</Hint>
      <Act onClick={() => run(() => api.save("POST", "/backup", "edusphere.campusly-backup"), "Backup downloaded")}><Download />Download backup</Act></Panel>
    <Panel heading="Test a backup"><Hint>Restores the file into a temporary area, counts the records, then removes them. Live data isn't touched.</Hint>
      <input ref={file} type="file" hidden aria-label="Backup file" onChange={(e) => { const f = e.target.files?.[0]; e.target.value = ""; setResult(null); if (f) run(async () => setResult(await api.upload("/backup/verify", f)), "The backup restores correctly"); }} />
      <Button variant="outline" onClick={() => file.current?.click()}><Upload />Choose backup file</Button>
      {result && <p className="mt-4 text-sm">Made {showTime(result.created_at)}. {result.rows} records in {Object.keys(result.tables).length} tables restored.</p>}</Panel></Grid>;
}
