/** Offering meeting times to parents. */
import { useState } from "react";
import { api } from "@/api";
import { SmartForm, type FormField } from "@/app/form";
import { Hint, Panel } from "@/app/kit";
import { useMeta, useRun } from "@/lib/core";

export function OfferTimes() {
  const run = useRun(), { user } = useMeta();
  const [n, setN] = useState(0);
  return <Panel className="max-w-2xl" heading="Offer meeting times"><Hint>The time is split into equal meetings. Parents of the students you teach can book one.</Hint>
    <SmartForm key={n} submit="Offer times" steps={[{ name: "", fields: [
      { name: "date", label: "Date", type: "date", required: true }, { name: "minutes", label: "Minutes for each meeting", type: "int", required: true, default: 15 }, { name: "start_time", label: "From", type: "time", required: true }, { name: "end_time", label: "To", type: "time", required: true },
      { name: "place", label: "Place", type: "string" }, ...(user.role === "teacher" ? [] : [{ name: "staff_id", label: "Staff member", type: "ref", ref: "staff", help: "Leave empty for yourself" } as FormField])] }]}
      onSubmit={async (v) => { if (await run(() => api.post("/meetings/open", v), (r) => `${r.created} meeting times added`)) setN(n + 1); }} /></Panel>;
}
