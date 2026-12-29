/** The inbox. */
import { useQueryClient } from "@tanstack/react-query";
import { CheckCheck, Mail } from "lucide-react";
import { api } from "@/api";
import { Bar } from "@/app/bits";
import { Act, Empty, Load, Status } from "@/app/kit";
import { showTime } from "@/lib/core";
import { cn } from "@/lib/utils";

export type Message = { id: number; title: string; body: string; at: string; read: boolean };

export function useMarkRead() {
  const client = useQueryClient();
  return async () => { await api.post("/inbox/read"); await client.invalidateQueries(); };
}

export function InboxPage() {
  const mark = useMarkRead();
  return <Load<Message[]> path="/inbox">{(items) => !items.length ? <Empty icon={Mail}>No messages.</Empty> : <>
    {items.some((i) => !i.read) && <Bar><Act variant="outline" onClick={mark}><CheckCheck />Mark all as read</Act></Bar>}
    <div className="grid max-w-3xl gap-3">{items.map((i) => <article key={i.id} className={cn("soft rounded-2xl border bg-card p-5", !i.read && "border-primary/50")}><div className="flex justify-between gap-4"><h3 className="font-semibold" translate="no">{i.title}</h3>{!i.read && <Status value="new">New</Status>}</div>
      <p className="my-2 whitespace-pre-wrap" translate="no">{i.body}</p><p className="text-sm text-muted-foreground">{showTime(i.at)}</p></article>)}</div></>}</Load>;
}
