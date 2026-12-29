/** Failed sign-ins and locked accounts. */
import { LockKeyhole } from "lucide-react";
import { api } from "@/api";
import { Act, Empty, Hint, Load, Records, Status } from "@/app/kit";
import { showTime, useCan, useRun } from "@/lib/core";

export function LockedAccounts() {
  const run = useRun(), can = useCan();
  return <><Hint>After 3 failed attempts an account pauses for 30 seconds. After 5 it locks for 15 minutes.</Hint>
    <Load<any[]> path="/locked-accounts">{(rows) => !rows.length ? <Empty icon={LockKeyhole}>No recent failed sign-ins.</Empty> : <Records rows={rows} keyOf={(r) => r.id} columns={[
      { label: "Name", cell: (r) => <span className="font-semibold">{r.name}</span> }, { label: "Username", cell: (r) => r.username }, { label: "Failed attempts", num: true, cell: (r) => r.failed_attempts },
      { label: "Locked until", cell: (r) => r.locked_until ? <Status value="locked">{showTime(r.locked_until)}</Status> : "Not locked" },
      { label: "Actions", actions: true, cell: (r) => can("login_protection", "edit") && <Act size="sm" variant="outline" onClick={() => run(() => api.post(`/users/${r.id}/unlock`), "Account unlocked")}>Unlock</Act> }]} />}</Load></>;
}
