import { motion } from "framer-motion";
import { ArrowLeft, Loader2 } from "lucide-react";
import { useEffect, useState, type FormEvent, type ReactNode } from "react";
import { Link, useNavigate } from "react-router-dom";
import { toast } from "sonner";
import { api, ApiError } from "@/api";
import campus from "@/assets/photos/campus.jpg";
import { PasswordInput, SmartForm, type FormField, type Step } from "@/app/form";
import { Logo } from "@/app/kit";
import { LanguageButton } from "@/app/LanguageButton";
import { ThemeButton } from "@/app/ThemeButton";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { t } from "@/i18n";

function Frame({ heading, about, error, children, foot }: { heading: string; about?: string; error?: string; children: ReactNode; foot: ReactNode }) {
  return (
    <main className="grid min-h-dvh bg-card lg:grid-cols-[minmax(0,1fr)_minmax(0,1.2fr)]">
      <div className="flex flex-col px-5 py-6 sm:px-10">
        <div className="flex items-center justify-between"><Link to="/" aria-label="EduSphere home"><Logo /></Link><span className="flex"><LanguageButton /><ThemeButton /></span></div>
        <motion.section initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.3 }} className="m-auto w-full max-w-sm py-10">
          <h1 className="text-2xl font-semibold">{heading}</h1>{about && <p className="mt-1.5 text-muted-foreground">{about}</p>}
          {error && <p role="alert" className="mt-4 rounded-lg border border-red-600/25 bg-red-600/8 px-4 py-3 text-sm font-medium text-bad">{error}</p>}
          <div className="mt-6">{children}</div><nav className="mt-6 flex justify-between text-sm font-medium [&_a]:text-link [&_a]:hover:underline">{foot}</nav>
        </motion.section>
        <p className="text-center text-sm text-muted-foreground">No account yet? <Link to="/demo" className="font-medium text-link hover:underline">Explore the demo school</Link></p>
      </div>
      <div className="relative hidden overflow-hidden bg-[#0c1b36] lg:block"><img src={campus} alt="A brick school building behind a wide green lawn" className="absolute inset-0 size-full object-cover" />
        <div className="absolute inset-x-0 bottom-0 bg-linear-to-t from-[#0c1b36] to-transparent p-10 pt-40 text-white"><p className="max-w-md text-2xl font-semibold text-balance">Attendance, results and fees, ready when the school day starts.</p></div></div>
    </main>
  );
}
const Back = () => <Link to="/login" className="inline-flex items-center gap-1"><ArrowLeft className="size-4" />Back to sign in</Link>;

type CodeStep = { step: "code"; token: string; email: string; wait: number };
/** Administrators also enter a code from their email. The server counts the tries and the minute between codes. */
function EnterCode({ start, onDone, onBack }: { start: CodeStep; onDone: () => void; onBack: (message?: string) => void }) {
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [code, setCode] = useState("");
  const [token, setToken] = useState(start.token);
  const [until, setUntil] = useState(() => Date.now() + start.wait * 1000);
  const [now, setNow] = useState(Date.now);
  const left = Math.max(0, Math.ceil((until - now) / 1000));
  useEffect(() => { const t = setInterval(() => setNow(Date.now()), 500); return () => clearInterval(t); }, []);
  const fail = (x: unknown, stop: number[]) => {
    const { message } = x as Error;
    toast.error(t(message));
    if (x instanceof ApiError && stop.includes(x.status)) return onBack(message);
    setError(message); setBusy(false);
  };
  const check = async (e: FormEvent) => {
    e.preventDefault();
    setBusy(true); setError("");
    try { await api.post("/auth/login/verify", { token, code }); onDone(); } catch (x) { setCode(""); fail(x, [401, 429]); }
  };
  const resend = async () => {
    setBusy(true); setError("");
    try {
      const r = await api.post<CodeStep>("/auth/login/resend", { token });
      setToken(r.token); setCode(""); setNow(Date.now()); setUntil(Date.now() + r.wait * 1000); setBusy(false);
      toast.success(t("New code sent"));
    } catch (x) { fail(x, [401]); }
  };
  return (
    <Frame heading="Check your email" about={`Enter the 6-digit code we sent to ${start.email}. It works for 10 minutes.`} error={error}
      foot={<button type="button" className="inline-flex items-center gap-1 text-link hover:underline" onClick={() => onBack()}><ArrowLeft className="size-4" />Back to sign in</button>}>
      <form className="grid gap-4" onSubmit={check}>
        <div className="grid gap-1.5"><Label htmlFor="code">Sign-in code</Label><Input id="code" className="h-11 text-center text-lg tracking-[0.4em] tabular-nums" inputMode="numeric" autoComplete="one-time-code" pattern="[0-9]{6}" title="6 digits" maxLength={6} required autoFocus value={code} onChange={(e) => setCode(e.target.value.replace(/\D/g, ""))} /></div>
        <Button size="lg" className="bg-primary h-11" disabled={busy || code.length < 6}>{busy && <Loader2 className="animate-spin" />}Sign in</Button>
        <Button type="button" variant="outline" className="h-11 tabular-nums" disabled={busy || left > 0} onClick={resend}>{left > 0 ? `Resend code in ${left}s` : "Resend code"}</Button>
      </form></Frame>
  );
}

export function SignIn({ onDone }: { onDone: () => void }) {
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [step, setStep] = useState<CodeStep | null>(null);
  const signIn = async (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const data = Object.fromEntries(new FormData(e.currentTarget));
    setBusy(true); setError("");
    try { const r = await api.post<CodeStep | { step: "done" }>("/auth/login", data); if (r.step === "code") { setStep(r); setBusy(false); } else onDone(); } catch (x) { setError((x as Error).message); setBusy(false); }
  };
  if (step) return <EnterCode start={step} onDone={onDone} onBack={(message = "") => { setStep(null); setError(message); }} />;
  return (
    <Frame heading="Sign in" about="Use the account your school gave you." error={error} foot={<><Link to="/forgot">Forgot password?</Link><Link to="/register">Register</Link></>}>
      <form className="grid gap-4" onSubmit={signIn}>
        <div className="grid gap-1.5"><Label htmlFor="username">Username</Label><Input id="username" name="username" className="h-11" autoComplete="username" required autoFocus /></div>
        <div className="grid gap-1.5"><Label htmlFor="password">Password</Label><PasswordInput id="password" name="password" className="h-11" autoComplete="current-password" required /></div>
        <Button size="lg" className="bg-primary mt-1 h-11" disabled={busy}>{busy && <Loader2 className="animate-spin" />}{busy ? "Signing in" : "Sign in"}</Button>
      </form></Frame>
  );
}

function OneForm({ heading, about, fields, steps, submit, send }: { heading: string; about?: string; fields?: FormField[]; steps?: Step[]; submit: string; send: (v: any) => Promise<{ message: string }> }) {
  const [error, setError] = useState("");
  const [done, setDone] = useState("");
  return <Frame heading={heading} about={done ? undefined : about} error={error} foot={<Back />}>
    {done ? <p className="rounded-lg bg-emerald-600/12 px-4 py-3 text-good">{done}</p> : <SmartForm fields={fields} steps={steps} submit={submit} onSubmit={async (v) => { setError(""); try { setDone((await send(v)).message); } catch (e) { setError((e as Error).message); } }} />}</Frame>;
}
const password: FormField = { name: "password", label: "New password", type: "password", required: true, min: 10, help: "At least 10 characters" };

export const Forgot = () => <OneForm heading="Reset your password" about="We'll email you a link that works once." submit="Send reset link" send={(v) => api.post("/auth/forgot", v)} fields={[{ name: "login", label: "Username or email", type: "string", required: true }]} />;
export function Reset() {
  const [token] = useState(() => location.hash.slice(1));
  const go = useNavigate();
  return <OneForm heading="Choose a new password" submit="Change password" fields={[password]} send={async (v) => { const r = await api.post("/auth/reset", { ...v, token }); go("/reset", { replace: true }); return r; }} />;
}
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
