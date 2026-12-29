/** Sending a message to a group of people. */
import { Send } from "lucide-react";
import { useState } from "react";
import { api } from "@/api";
import { SmartForm } from "@/app/form";
import { Hint, Panel } from "@/app/kit";
import { title, useMeta, useRun } from "@/lib/core";

export function SendMessage() {
  const run = useRun();
  const { channels } = useMeta();
  const [n, setN] = useState(0);
  const off = Object.keys(channels).filter((c) => !channels[c]);
  return <Panel className="max-w-2xl" heading={<span className="flex items-center gap-2"><Send className="size-4" />Send a message</span>}>
    {off.length > 0 && <Hint>Not set up on this server: {off.map(title).join(", ")}.</Hint>}
    <SmartForm key={n} submit="Send message" steps={[{ name: "", fields: [
      { name: "channel", label: "Send by", type: "choice", choices: Object.keys(channels).filter((c) => channels[c]), required: true, default: "in_app" },
      { name: "audience", label: "To", type: "choice", choices: ["everyone", "staff", "teachers", "parents", "students"], required: true, default: "everyone" },
      { name: "section_id", label: "Only this section", type: "ref", ref: "sections" }, { name: "title", label: "Title", type: "string", required: true }, { name: "body", label: "Message", type: "text", required: true }] }]}
      onSubmit={async (v) => { if (await run(() => api.post("/notifications/send", v), (r) => `Sent to ${r.people} people`)) setN(n + 1); }} /></Panel>;
}
