import { ArrowRight, BedDouble, BookOpenCheck, Bus, GraduationCap, IdCard, Landmark, LibraryBig, Presentation, School, ShieldCheck, UsersRound, Wallet, type LucideIcon } from "lucide-react";
import { Link } from "react-router-dom";
import { Logo } from "@/app/kit";
import { LanguageButton } from "@/app/LanguageButton";
import { ThemeButton } from "@/app/ThemeButton";
import { Button } from "@/components/ui/button";
import { ROLES } from "@/lib/catalog";
import { useDemo } from "@/lib/core";

export const ROLE_ICONS: Record<string, LucideIcon> = { super_admin: ShieldCheck, school_admin: School, principal: Landmark, vice_principal: GraduationCap, accountant: Wallet, teacher: Presentation, receptionist: IdCard, librarian: LibraryBig, transport_manager: Bus, hostel_warden: BedDouble, parent: UsersRound, student: BookOpenCheck };
export function RolePicker() {
  const { enter } = useDemo();
  return <ul className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">{ROLES.map(([key, name, does]) => { const Icon = ROLE_ICONS[key]; return <li key={key}><button type="button" onClick={() => enter(key)} className="soft lift group flex h-full w-full items-center gap-4 rounded-xl border bg-card p-4 text-left focus-visible:ring-3 focus-visible:ring-ring/50 focus-visible:outline-none">
    <span className="grid size-10 shrink-0 place-items-center rounded-lg bg-secondary text-link"><Icon className="size-5" aria-hidden /></span><span className="flex-1"><b className="block font-semibold">{name}</b><span className="text-sm text-muted-foreground">{does}</span></span><ArrowRight className="size-4 text-muted-foreground transition-transform group-hover:translate-x-1" aria-hidden /></button></li>; })}</ul>;
}
export default function Demo() {
  return <main className="mx-auto min-h-dvh max-w-6xl px-5 py-6"><div className="flex items-center gap-2"><Link to="/" aria-label="EduSphere home" className="mr-auto"><Logo /></Link><LanguageButton /><ThemeButton /><Button variant="outline" asChild><Link to="/login">Sign in</Link></Button></div>
    <h1 className="mt-14 text-3xl font-semibold">Explore the demo school</h1><p className="mt-2 mb-8 max-w-2xl text-muted-foreground">Choose a role to open its dashboard. Greenfield International School and everyone in it are fictional, so you can click, edit and approve freely.</p><RolePicker /></main>;
}
