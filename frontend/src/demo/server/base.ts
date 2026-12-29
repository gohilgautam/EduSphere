/** What every part of the demo server uses: who is signed in, form fields and errors. */
import type { Field } from "@/api";
import { byId, CHILDREN, label, ME, PORTRAIT, rows } from "@/demo/data";
import source from "@/demo/meta.json";

export type Body = Record<string, any>;
export const roles = source.roles as unknown as Record<string, Record<string, { a: string[]; l: Record<string, string> }>>;
export const perms = source.permissions as { grid: Record<string, Record<string, string>> };
const portraits = import.meta.glob<string>("../../assets/people/*.jpg", { eager: true, import: "default", query: "?url" });
export const portrait = (staff?: number | null) => (staff && PORTRAIT[staff] ? portraits[`../../assets/people/${PORTRAIT[staff]}.jpg`] : undefined);
export class Stop extends Error { constructor(public status: number, message: string) { super(message); } }
export const stop = (message: string, status = 400): never => { throw new Stop(status, message); };

/** Pictures chosen in the demo, by role. They last until the page reloads. */
export const chosen = new Map<string, string | null>();

export const dataUrl = (file: Blob) => new Promise<string>((done, fail) => { const r = new FileReader(); r.onload = () => done(r.result as string); r.onerror = () => fail(r.error); r.readAsDataURL(file); });
export const NOT_HERE = "This action isn't part of the demo. It works when you sign in to your own school.";
export const fields: Record<string, Field[]> = Object.fromEntries(source.modules.flatMap((m) => m.lists.map((l) => [l.key, l.fields as unknown as Field[]])));

const PEOPLE: Record<string, { name: string; username: string }> = {
  super_admin: { name: "System Administrator", username: "system.administrator" }, parent: { name: "Rahul Sharma", username: "rahul.sharma" }, student: { name: "Aarav Sharma", username: "aarav.sharma" },
};

export const person = (role: string) => { const id = ME[role as keyof typeof ME]; return id ? { id, name: label("staff", id).replace(/ \(.*/, ""), username: byId("users", id)!.username } : { id: { parent: 139, student: 140 }[role] ?? 141, ...PEOPLE[role] }; };
export const mySections = () => rows("teaching_assignments").filter((t) => t.staff_id === ME.teacher).map((t) => t.section_id as number);
export const kids = (role: string) => (role === "student" ? CHILDREN.slice(0, 1) : CHILDREN);
export const ID = (role: string) => person(role).id as number;
