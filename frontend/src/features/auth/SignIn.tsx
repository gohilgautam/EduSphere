/** Signing in, with an emailed code for administrators. */
import { ArrowLeft, Loader2 } from "lucide-react";
import { useEffect, useState, type FormEvent } from "react";
import { Link } from "react-router-dom";
import { toast } from "sonner";
import { api, ApiError } from "@/api";
import { PasswordInput } from "@/app/form";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { t } from "@/i18n";
import { Frame } from "./Frame";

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
        <div className="grid gap-1.5"><Label htmlFor="username">Username or email</Label><Input id="username" name="username" className="h-11" autoComplete="username" autoCapitalize="none" aria-describedby="username-help" required autoFocus /><p id="username-help" className="text-sm text-muted-foreground">If your family shares one email, use your username.</p></div>
        <div className="grid gap-1.5"><Label htmlFor="password">Password</Label><PasswordInput id="password" name="password" className="h-11" autoComplete="current-password" required /></div>
        <Button size="lg" className="bg-primary mt-1 h-11" disabled={busy}>{busy && <Loader2 className="animate-spin" />}{busy ? "Signing in" : "Sign in"}</Button>
      </form></Frame>
  );
}
