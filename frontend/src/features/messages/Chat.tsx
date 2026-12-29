/** Private messages between teachers and families. */
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowLeft, MessagesSquare, Send, UsersRound } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { api } from "@/api";
import { SmartForm } from "@/app/form";
import { Act, Avatar, Empty, Load, Modal, None } from "@/app/kit";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { showTime, useMeta, useRun } from "@/lib/core";
import { cn } from "@/lib/utils";

type Contact = { id: number; name: string; about: string; photo?: string; unread: number; last: string | null; at: string | null; can_write: boolean };
type Chat = { id: number; mine: boolean; body: string; at: string; read: boolean };

function Conversation({ person, back }: { person: Contact; back: () => void }) {
  const client = useQueryClient(), run = useRun();
  const [text, setText] = useState("");
  const end = useRef<HTMLDivElement>(null);
  const { data, error } = useQuery({ queryKey: ["chat", person.id], queryFn: () => api.get<Chat[]>(`/chat/${person.id}`), refetchInterval: 10_000 });
  const last = data?.at(-1)?.id;
  useEffect(() => { end.current?.scrollIntoView({ block: "nearest" }); }, [last]);
  // Opening a conversation marks it as read, so the counts elsewhere need refreshing.
  useEffect(() => { if (data && person.unread) { void client.invalidateQueries({ queryKey: ["/chat"] }); void client.invalidateQueries({ queryKey: ["meta"] }); void client.invalidateQueries({ queryKey: ["/todo"] }); } }, [last, !!data]);
  const send = async () => { if (text.trim() && await run(() => api.post(`/chat/${person.id}`, { body: text.trim() }))) setText(""); };
  return <div className="flex h-[min(70dvh,42rem)] flex-col">
    <header className="flex items-center gap-3 border-b p-4"><Button variant="ghost" size="icon" className="md:hidden" aria-label="Back to people" onClick={back}><ArrowLeft /></Button><Avatar name={person.name} photo={person.photo} />
      <div className="min-w-0"><h2 className="truncate font-semibold" translate="no">{person.name}</h2><p className="truncate text-sm text-muted-foreground" translate="no">{person.about}</p></div></header>
    <div className="flex-1 space-y-3 overflow-y-auto p-4" role="log" aria-label="Conversation">{error ? <None>{error.message}</None> : data && !data.length ? <None>No messages yet. Say hello.</None> : data?.map((m) => (
      <div key={m.id} className={cn("w-fit max-w-[85%] rounded-2xl px-4 py-2.5", m.mine ? "ml-auto bg-primary text-white" : "bg-muted")}><p className="break-words whitespace-pre-wrap" translate="no">{m.body}</p>
        <p className={cn("mt-1 text-xs", m.mine ? "text-white/80" : "text-muted-foreground")}>{showTime(m.at)}{m.mine && m.read && <span className="ml-2">Read</span>}</p></div>))}<div ref={end} /></div>
    {person.can_write ? <form className="flex items-end gap-2 border-t p-3" onSubmit={(e) => { e.preventDefault(); void send(); }}>
      <Textarea rows={2} className="max-h-40 min-h-11 flex-1" aria-label="Message" placeholder="Write a message" maxLength={4000} value={text} onChange={(e) => setText(e.target.value)} />
      <Act disabled={!text.trim()} onClick={send}><Send />Send</Act></form> : <p className="border-t p-4 text-sm text-muted-foreground">You can no longer write to this person.</p>}</div>;
}

export function ChatPage() {
  const { user } = useMeta();
  const run = useRun();
  const [open, setOpen] = useState<number | null>(null);
  const [q, setQ] = useState("");
  const [group, setGroup] = useState(false);
  return <>{user.role === "teacher" && <div className="mb-4"><Button variant="outline" onClick={() => setGroup(true)}><UsersRound />Write to a class</Button></div>}
    <Load<Contact[]> path="/chat">{(people) => {
      const person = people.find((p) => p.id === open);
      if (!people.length) return <Empty icon={MessagesSquare}>{user.role === "teacher" ? "No students or parents in your classes have an account yet." : "Your class has no teachers with an account yet."}</Empty>;
      return <div className="soft grid overflow-hidden rounded-2xl border bg-card md:grid-cols-[20rem_1fr]">
        <div className={cn("border-r", person && "max-md:hidden")}><div className="border-b p-3"><Input type="search" aria-label="Find a person" placeholder="Find a person" value={q} onChange={(e) => setQ(e.target.value)} /></div>
          <ul className="max-h-[min(62dvh,38rem)] divide-y overflow-y-auto">{people.filter((p) => `${p.name} ${p.about}`.toLowerCase().includes(q.toLowerCase())).map((p) => (
            <li key={p.id}><button type="button" aria-current={p.id === open || undefined} onClick={() => setOpen(p.id)} className={cn("flex w-full items-center gap-3 px-4 py-3 text-left hover:bg-accent focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none focus-visible:ring-inset", p.id === open && "bg-secondary")}><Avatar name={p.name} photo={p.photo} />
              <span className="min-w-0 flex-1"><span className="block truncate font-medium" translate="no">{p.name}</span><span className="block truncate text-sm text-muted-foreground" translate="no">{p.last ?? p.about}</span></span>
              {p.unread > 0 && <b className="grid h-5 min-w-5 place-items-center rounded-full bg-primary px-1.5 text-xs text-white">{p.unread}</b>}</button></li>))}</ul></div>
        <div className={cn(!person && "max-md:hidden")}>{person ? <Conversation key={person.id} person={person} back={() => setOpen(null)} /> : <div className="grid h-full min-h-72 place-items-center p-6 text-muted-foreground">Choose a person to read and write messages.</div>}</div></div>; }}</Load>
    {group && <Modal heading="Write to a class" about="Each person gets their own private message." onClose={() => setGroup(false)}><SmartForm submit="Send message" fields={[
      { name: "section_id", label: "Section", type: "ref", ref: "sections", required: true }, { name: "to", label: "To", type: "choice", choices: ["both", "parents", "students"], names: { both: "Parents and students" }, required: true, default: "both" }, { name: "body", label: "Message", type: "text", required: true }]}
      onSubmit={async ({ section_id, ...v }) => { if (await run(() => api.post(`/chat/class/${section_id}`, v), (r) => `Sent to ${r.people} people`)) setGroup(false); }} /></Modal>}</>;
}
