/** Private messages. */
import { byId, inSection, label, rows } from "@/demo/data";
import { ID, kids, portrait } from "./base";

type Chat = { a: number; b: number; body: string; at: string; read: boolean };
const ago = (minutes: number) => new Date(Date.now() - minutes * 60_000).toISOString();

export let chats: Chat[] = [
  { a: 139, b: 16, body: "Hello, how is Diya getting on with fractions?", at: ago(1500), read: true }, { a: 16, b: 139, body: "She is doing well. A little practice with word problems at home would help.", at: ago(1440), read: true },
  { a: 139, b: 16, body: "Thank you, we will do that. Could we also talk at the meeting on Friday?", at: ago(35), read: false }, { a: 15, b: 140, body: "Well done on your last test, Aarav.", at: ago(90), read: false },
];

export const markChatRead = (from: number, to: number) => { chats = chats.map((c) => (c.a === from && c.b === to ? { ...c, read: true } : c)); };
export const waitingChats = (role: string) => chats.filter((c) => c.b === ID(role) && !c.read).length;

export function contacts(role: string) {
  const me = ID(role), found = new Map<number, { name: string; about: string }>();
  if (role === "teacher") { found.set(139, { name: "Rahul Sharma", about: "Parent of Diya Sharma" }); for (const s of inSection(44).slice(0, 12)) found.set(10000 + s.id, { name: s.full_name, about: label("sections", 44) }); }
  else for (const id of kids(role)) for (const a of rows("teaching_assignments").filter((x) => x.section_id === byId("students", id)!.section_id)) { const s = byId("staff", a.staff_id)!, old = found.get(s.user_id), name = label("subjects", a.subject_id); found.set(s.user_id, { name: s.full_name, about: old ? `${old.about}, ${name}` : name }); }
  return [...found].map(([id, p]) => { const talk = chats.filter((c) => (c.a === me && c.b === id) || (c.a === id && c.b === me)), last = talk.at(-1); return { id, ...p, photo: id <= 138 ? portrait(id) : undefined, unread: talk.filter((c) => c.b === me && !c.read).length, last: last?.body ?? null, at: last?.at ?? null, can_write: true }; })
    .sort((x, y) => (y.at ?? "").localeCompare(x.at ?? "") || x.name.localeCompare(y.name));
}
