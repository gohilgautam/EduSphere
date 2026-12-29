/** Registering with a school code. */
import { ArrowLeft } from "lucide-react";
import { useState } from "react";
import { api } from "@/api";
import { SmartForm } from "@/app/form";
import { Back, Frame } from "./Frame";
import { password } from "./fields";

type Joining = { school_code: string; role: string; school?: { name: string; grades: { id: number; name: string }[] }; class_id?: number; student_no?: string };

/** School first. Parents then name their child, and only see the rest once the grade and student ID match. */
export function Register() {
  const [at, setAt] = useState<"school" | "child" | "you">("school");
  const [who, setWho] = useState<Joining>({ school_code: "", role: "" });
  const [error, setError] = useState("");
  const [done, setDone] = useState("");
  const attempt = async (work: () => Promise<void>) => { setError(""); try { await work(); } catch (e) { setError((e as Error).message); } };
  const back = (to: "school" | "child") => <button type="button" className="inline-flex items-center gap-1 text-link hover:underline" onClick={() => { setError(""); setAt(to); }}><ArrowLeft className="size-4" />Previous step</button>;
  if (done) return <Frame heading="Register" foot={<Back />}><p className="rounded-lg bg-emerald-600/12 px-4 py-3 text-good">{done}</p></Frame>;
  if (at === "school") return <Frame heading="Register" about="The school checks each request before activating the account." error={error} foot={<Back />}>
    <SmartForm key="school" submit="Next" fields={[{ name: "school_code", label: "School code", type: "string", required: true, default: who.school_code, help: "Ask the school office if you don't know it" }, { name: "role", label: "I am a", type: "choice", choices: ["parent", "student", "teacher"], required: true, default: who.role }]}
      onSubmit={(v) => attempt(async () => { const school = await api.get<NonNullable<Joining["school"]>>(`/auth/school?code=${encodeURIComponent(v.school_code.trim())}`); setWho({ school_code: v.school_code, role: v.role, school }); setAt(v.role === "parent" ? "child" : "you"); })} /></Frame>;
  if (at === "child") return <Frame heading="Your child" about="Choose the grade and enter the student ID. Both must match the school's records." error={error} foot={back("school")}>
    <SmartForm key="child" submit="Next" fields={[{ name: "class_id", label: "Grade", type: "choice", required: true, default: who.class_id ? String(who.class_id) : null, choices: who.school!.grades.map((g) => String(g.id)), names: Object.fromEntries(who.school!.grades.map((g) => [g.id, g.name])) },
      { name: "student_no", label: "Student ID", type: "string", required: true, default: who.student_no, help: "The number on your child's ID card" }]}
      onSubmit={(v) => attempt(async () => { const child = { class_id: Number(v.class_id), student_no: v.student_no as string }; await api.post("/auth/register/child", { school_code: who.school_code, ...child }); setWho({ ...who, ...child }); setAt("you"); })} /></Frame>;
  return <Frame heading="Your details" about={who.role === "parent" ? "Your child's details match. Now tell the school about you." : undefined} error={error} foot={back(who.role === "parent" ? "child" : "school")}>
    <SmartForm key="you" submit="Send request" steps={[
      { name: "You", fields: [{ name: "full_name", label: "Full name", type: "string", required: true, min: 2 }, { name: "email", label: "Email", type: "email" }, { name: "phone", label: "Phone", type: "tel" }] },
      { name: "Account", fields: [{ name: "username", label: "Choose a username", type: "string", required: true, min: 3, help: "Letters, numbers, dots, dashes and @" }, { ...password, label: "Choose a password" }] }]}
      onSubmit={(v) => attempt(async () => { const { school, ...rest } = who; setDone((await api.post<{ message: string }>("/auth/register", { ...rest, ...v })).message); })} /></Frame>;
}
