import { motion } from "framer-motion";
import { ArrowRight, Check, DatabaseBackup, History, ShieldCheck } from "lucide-react";
import { lazy, Suspense } from "react";
import { Link } from "react-router-dom";
import { LanguageButton } from "@/app/LanguageButton";
import { ThemeButton } from "@/app/ThemeButton";
import { Logo } from "@/app/kit";
import campus from "@/assets/photos/campus.jpg";
import classroom from "@/assets/photos/classroom.jpg";
import desk from "@/assets/photos/desk.jpg";
import library from "@/assets/photos/library.jpg";
import { Button } from "@/components/ui/button";
import { RolePicker } from "@/features/demo/RolePicker";
import { AREAS, ICONS } from "@/lib/catalog";
import { usePrefs } from "@/lib/prefs";

const CampusScene = lazy(() => import("./CampusScene"));
const ObjectsScene = lazy(() => import("./ObjectsScene"));
const rise = { initial: { opacity: 0, y: 16 }, whileInView: { opacity: 1, y: 0 }, viewport: { once: true, margin: "-60px" }, transition: { duration: 0.4 } };
const Waiting = () => <div className="absolute inset-0 grid place-items-center" role="status" aria-label="Loading 3D view"><img src="/icon.svg" alt="" className="size-14 animate-pulse" /></div>;

const STORIES: [string, string, string, string, string[]][] = [
  ["The first bell", "Teachers mark a class in under a minute, on a phone or a laptop. Parents and the office see it straight away.", classroom, "An empty classroom with wooden desks and a green chalkboard", ["Attendance for students, staff and hostels", "Timetables for each class and teacher", "Homework and online lessons"]],
  ["Exam week", "Marks go from teacher to principal to report card without being typed twice.", desk, "Books, an apple and pencils on a teacher's desk", ["Exam papers and mark sheets", "Approval before results are published", "Report cards ready to print"]],
  ["The rest of the campus", "The library, buses, hostel, stores and front desk use the same student records as the office.", library, "Library shelves filled with books", ["Loans, returns and fines", "Bus routes and live positions", "Rooms, visitors and stock"]],
];

const shots = import.meta.glob<string>("../../assets/shots/*.webp", { eager: true, import: "default", query: "?url" });

export default function Landing() {
  const { dark } = usePrefs();
  const total = AREAS.reduce((n, a) => n + a.modules.length, 0), shot = shots[`../../assets/shots/dashboard-${dark ? "dark" : "light"}.webp`];
  return (
    <div className="min-h-dvh overflow-x-clip">
      <header className="sticky top-0 z-30 border-b bg-card"><nav aria-label="Main" className="mx-auto flex h-16 max-w-7xl items-center gap-1 px-5 sm:gap-2">
        <Logo className="mr-auto" />{[["Product", "#product"], ["Modules", "#modules"], ["Demo", "#demo"]].map(([name, to]) => <a key={to} href={to} className="rounded-lg px-3 py-2 text-sm font-medium hover:bg-accent max-md:hidden">{name}</a>)}
        <LanguageButton /><ThemeButton /><Button asChild><Link to="/login">Sign in</Link></Button></nav></header>
      <main>
        <section className="border-b bg-linear-to-b from-[#dcebfa] to-[#f3f6f3] dark:from-[#101d38] dark:to-[#0b1424]"><div className="mx-auto grid max-w-[1500px] items-center lg:min-h-[calc(100dvh-8rem)] lg:grid-cols-[minmax(0,0.8fr)_minmax(0,1.35fr)]">
          <motion.div initial={{ opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.45 }} className="px-5 pt-12 lg:py-16 lg:pl-12">
            <h1 className="text-4xl leading-[1.1] font-semibold sm:text-5xl">Run your whole school from one place</h1>
            <p className="mt-5 max-w-lg text-lg text-slate-600 dark:text-slate-300">EduSphere keeps admissions, attendance, exams, fees and daily operations in one set of records, so the office, teachers and families work from the same facts.</p>
            <div className="mt-8 flex flex-wrap gap-3"><Button asChild size="lg" className="h-11 px-6"><Link to="/demo">Explore the demo<ArrowRight /></Link></Button><Button asChild size="lg" variant="outline" className="h-11 bg-card px-6"><Link to="/register">Register with your school</Link></Button></div>
          </motion.div>
          <div className="relative h-[340px] sm:h-[460px] lg:h-[620px]"><Suspense fallback={<Waiting />}><CampusScene className="absolute inset-0" /></Suspense><p className="pointer-events-none absolute inset-x-0 bottom-3 text-center text-sm text-slate-600 dark:text-slate-300">Drag to look around the campus</p></div>
        </div></section>

        <section id="product" className="mx-auto max-w-6xl scroll-mt-20 px-5 py-20"><motion.div {...rise}>
          <h2 className="text-3xl font-semibold">The school day on one screen</h2><p className="mt-3 max-w-2xl text-muted-foreground">Each of the 12 roles opens to its own dashboard. This one belongs to a school administrator. The school and its figures are fictional.</p>
          {shot && <img src={shot} width={1440} height={900} loading="lazy" alt="Administrator dashboard with student totals, attendance, fees, a calendar and recent admissions" className="mt-8 h-auto w-full rounded-xl border shadow-2xl shadow-slate-900/15" />}</motion.div></section>

        <section className="border-y bg-card"><div className="mx-auto grid max-w-6xl gap-16 px-5 py-20">{STORIES.map(([name, text, photo, alt, points], i) => <motion.div key={name} {...rise} className="grid items-center gap-8 md:grid-cols-2 md:gap-14">
          <img src={photo} alt={alt} loading="lazy" className={`aspect-[3/2] w-full rounded-xl object-cover ${i % 2 ? "md:order-2" : ""}`} />
          <div><h2 className="text-2xl font-semibold">{name}</h2><p className="mt-3 text-muted-foreground">{text}</p><ul className="mt-5 grid gap-2.5">{points.map((x) => <li key={x} className="flex gap-3"><Check className="mt-0.5 size-5 shrink-0 text-good" aria-hidden />{x}</li>)}</ul></div></motion.div>)}</div></section>

        <section id="modules" className="mx-auto max-w-6xl scroll-mt-20 px-5 py-20"><div className="grid items-center gap-6 lg:grid-cols-[1fr_1.1fr]"><div><h2 className="text-3xl font-semibold">{total} modules, one student record</h2><p className="mt-3 max-w-xl text-muted-foreground">Enroll a student once and they appear in attendance, exams, fees, transport and the library. Turn access on or off for each role.</p></div>
          <div className="relative h-72 sm:h-80"><Suspense fallback={<Waiting />}><ObjectsScene className="absolute inset-0" /></Suspense></div></div>
          <div className="mt-8 columns-1 gap-10 sm:columns-2 lg:columns-4">{AREAS.map((a) => <div key={a.name} className="mb-8 break-inside-avoid"><h3 className="border-b pb-2 font-semibold">{a.name}</h3><ul className="mt-2 grid gap-1 text-sm">{a.modules.map(([key, name]) => { const Icon = ICONS[key]; return <li key={key} className="flex items-center gap-2.5 py-1"><Icon className="size-4 shrink-0 text-link" aria-hidden />{name}</li>; })}</ul></div>)}</div></section>

        <section id="demo" className="scroll-mt-16 border-y bg-card"><div className="mx-auto max-w-6xl px-5 py-20"><h2 className="text-3xl font-semibold">Try it as anyone in the school</h2><p className="mt-3 mb-8 max-w-2xl text-muted-foreground">Open the demo school as any role. Nothing to install, and nothing you change is kept.</p><RolePicker /></div></section>

        <section className="relative overflow-hidden bg-[#0c1b36] text-white"><img src={campus} alt="" loading="lazy" className="absolute inset-0 size-full object-cover opacity-25" /><div className="relative mx-auto grid max-w-6xl gap-10 px-5 py-20 lg:grid-cols-2">
          <div><h2 className="text-3xl font-semibold">Built to look after school records</h2><p className="mt-3 max-w-md text-slate-200">People see only what their role needs. Parents see their own children, and teachers see their own classes.</p><Button asChild size="lg" className="mt-7 h-11 bg-white px-6 text-[#0c1b36] hover:bg-slate-100"><Link to="/login">Sign in to your school<ArrowRight /></Link></Button></div>
          <ul className="grid gap-5">{([[ShieldCheck, "Ten permissions for every module", "Set them role by role, from viewing to approving."], [History, "A record of every change", "See who changed what, and when."], [DatabaseBackup, "Encrypted backups", "Test a backup before you need it."]] as const).map(([Icon, name, text]) => <li key={name} className="flex gap-4"><Icon className="mt-0.5 size-6 shrink-0 text-emerald-300" aria-hidden /><span><b className="block font-semibold">{name}</b><span className="text-slate-200">{text}</span></span></li>)}</ul></div></section>
      </main>
      <footer className="border-t bg-card"><div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-4 px-5 py-8 text-sm text-muted-foreground"><Logo className="text-base text-foreground" /><nav className="flex flex-wrap gap-5 [&_a]:hover:underline"><Link to="/demo">Demo</Link><Link to="/login">Sign in</Link><Link to="/register">Register</Link><Link to="/forgot">Forgot password</Link></nav></div></footer>
    </div>
  );
}
