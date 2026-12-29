/** Badges a student has earned. */
import { Award } from "lucide-react";
import { Empty, Load } from "@/app/kit";
import { showDate, title } from "@/lib/core";

type Badge = { title: string; kind: string; about: string | null; on: string | null };

export function Badges() {
  return <Load<{ children: { id: number; student: { name: string } }[] }> path="/portal">{({ children }) => !children.length ? <Empty icon={Award}>No student record is linked to this account yet.</Empty> : <div className="grid gap-6">{children.map((c) => (
    <section key={c.id}>{children.length > 1 && <h2 className="mb-3 text-lg font-semibold" translate="no">{c.student.name}</h2>}<Load<Badge[]> path={`/badges/${c.id}`}>{(items) => !items.length ? <Empty icon={Award}>No badges yet. They come from good attendance, homework, marks and clubs.</Empty> : <ul className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">{items.map((b, i) => (
      <li key={i} className="soft flex items-center gap-4 rounded-2xl border bg-card p-4"><span className="grid size-12 shrink-0 place-items-center rounded-full bg-amber-500/15 text-warn"><Award className="size-6" aria-hidden /></span><span className="min-w-0"><b className="block font-semibold">{b.title}</b><span className="block text-sm text-muted-foreground">{b.about ?? title(b.kind)}</span>{b.on && <span className="text-xs text-muted-foreground">{showDate(b.on)}</span>}</span></li>))}</ul>}</Load></section>))}</div>}</Load>;
}
