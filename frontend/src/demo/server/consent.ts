/** Consent forms. */
import { byId, CHILDREN, rows, TODAY } from "@/demo/data";
import { scope } from "./records";

export const consentFor = () => scope("parent", "consent_forms").flatMap((f) => CHILDREN.map((c) => byId("students", c)!).filter((c) => !f.section_id || f.section_id === c.section_id).map((c) => { const r = rows("consent_replies").find((x) => x.form_id === f.id && x.student_id === c.id); return { id: f.id, title: f.title, details: f.details, due_on: f.due_on, open: f.due_on >= TODAY, student_id: c.id, student: c.full_name, answer: r?.answer ?? null, signed_name: r?.signed_name ?? null }; }));
