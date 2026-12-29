/** The greeting and page layout that every dashboard uses. */
import type { LucideIcon } from "lucide-react";
import type { ReactNode } from "react";
import { Link } from "react-router-dom";
import campus from "@/assets/photos/campus.jpg";
import { Button } from "@/components/ui/button";
import { locale } from "@/i18n";
import { useCan, useMeta } from "@/lib/core";
import { cn } from "@/lib/utils";

type Quick = { to: string; label: string; icon: LucideIcon; module: string; action?: string };

/** Greeting, date and the few things this role does most. Leaders also see the campus. */
export function Welcome({ about, quick = [], photo }: { about: string; quick?: Quick[]; photo?: boolean }) {
  const { user, today } = useMeta();
  const can = useCan();
  const hour = new Date().getHours();
  const day = new Date(`${today}T00:00:00Z`).toLocaleDateString(locale(), { weekday: "long", day: "numeric", month: "long", year: "numeric", timeZone: "UTC" });
  const actions = quick.filter((x) => can(x.module, x.action ?? "view"));
  return (
    <section className={cn("relative overflow-hidden rounded-xl", photo ? "bg-[#0c1b36] text-white" : "")}>
      {photo && <><img src={campus} alt="" className="absolute inset-y-0 right-0 h-full w-full object-cover object-[50%_42%] sm:w-3/5" /><div aria-hidden className="absolute inset-0 bg-[#0c1b36]/80 sm:bg-transparent sm:bg-linear-to-r sm:from-[#0c1b36] sm:from-42% sm:to-[#0c1b36]/10" /></>}
      <div className={cn("relative", photo && "p-5 sm:p-7")}>
        <p className={cn("text-sm", photo ? "text-slate-200" : "text-muted-foreground")}>{day}</p>
        <h1 className="mt-1 text-2xl font-semibold sm:text-[1.75rem]">{hour < 12 ? "Good morning" : hour < 17 ? "Good afternoon" : "Good evening"}, {user.name}</h1>
        <p className={cn("mt-1 max-w-xl", photo ? "text-slate-200" : "text-muted-foreground")}>{about}</p>
        {actions.length > 0 && <div className="mt-4 flex flex-wrap gap-2">{actions.map((x, i) => (
          <Button key={x.label} asChild variant={i ? "outline" : "default"} className={photo ? (i ? "border-white/25 bg-[#0c1b36]/75 text-white hover:bg-white/15 hover:text-white dark:bg-[#0c1b36]/75" : "bg-white text-[#0c1b36] hover:bg-slate-100") : i ? "bg-card" : ""}><Link to={x.to}><x.icon />{x.label}</Link></Button>))}</div>}
      </div>
    </section>
  );
}

export const Page = ({ children }: { children: ReactNode }) => <div className="grid grid-cols-1 gap-5">{children}</div>;
export const Wide = ({ children }: { children: ReactNode }) => <div className="grid grid-cols-1 gap-5 lg:grid-cols-2 xl:grid-cols-3">{children}</div>;

export const Toggle = <T extends string>({ value, options, onChange, label }: { value: T; options: readonly T[]; onChange: (v: T) => void; label: string }) => <span role="group" aria-label={label} className="flex rounded-lg bg-muted p-0.5">{options.map((o) => (
  <button key={o} type="button" aria-pressed={o === value} onClick={() => onChange(o)} className={cn("rounded-md px-2.5 py-1 text-xs font-medium focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none", o === value ? "bg-card shadow-sm" : "text-muted-foreground hover:text-foreground")}>{o}</button>))}</span>;
