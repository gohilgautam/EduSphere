/** The page around every sign-in form. */
import { motion } from "framer-motion";
import { ArrowLeft, TriangleAlert } from "lucide-react";
import { useState, type ReactNode } from "react";
import { Link } from "react-router-dom";
import { LanguageButton } from "@/app/LanguageButton";
import { ThemeButton } from "@/app/ThemeButton";
import { SmartForm, type FormField, type Step } from "@/app/form";
import { Logo } from "@/app/kit";
import campus from "@/assets/photos/campus.jpg";

export function Frame({ heading, about, error, children, foot }: { heading: string; about?: string; error?: string; children: ReactNode; foot: ReactNode }) {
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

export const Back = () => <Link to="/login" className="inline-flex items-center gap-1"><ArrowLeft className="size-4" />Back to sign in</Link>;

/** What the server says when a form is sent. A warning shows in red, in place of the message. */
type Reply = { message: string; warning?: string };
const box = "rounded-lg px-4 py-3";

export function OneForm({ heading, about, fields, steps, submit, send }: { heading: string; about?: string; fields?: FormField[]; steps?: Step[]; submit: string; send: (v: any) => Promise<Reply> }) {
  const [error, setError] = useState("");
  const [done, setDone] = useState<Reply | null>(null);
  return <Frame heading={heading} about={done ? undefined : about} error={error} foot={<Back />}>
    {done ? <div className="grid gap-3">
      {!done.warning && <p role="status" className={`${box} bg-emerald-600/12 text-good`}>{done.message}</p>}
      {done.warning && <p role="alert" className={`${box} flex items-start gap-3 border border-red-600/25 bg-red-600/8 font-medium text-bad`}><TriangleAlert aria-hidden className="mt-0.5 size-5 shrink-0" /><span>{done.warning}</span></p>}
    </div> : <SmartForm fields={fields} steps={steps} submit={submit} onSubmit={async (v) => { setError(""); try { setDone(await send(v)); } catch (e) { setError((e as Error).message); } }} />}</Frame>;
}
