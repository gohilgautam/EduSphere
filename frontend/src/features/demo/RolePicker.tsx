/** Choosing whose demo account to look around with. */
import { ArrowRight, BedDouble, BookOpenCheck, Bus, GraduationCap, IdCard, Landmark, LibraryBig, Presentation, School, ShieldCheck, UsersRound, Wallet, type LucideIcon } from "lucide-react";
import { ROLES } from "@/lib/catalog";
import { useDemo } from "@/lib/core";

export const ROLE_ICONS: Record<string, LucideIcon> = { super_admin: ShieldCheck, school_admin: School, principal: Landmark, vice_principal: GraduationCap, accountant: Wallet, teacher: Presentation, receptionist: IdCard, librarian: LibraryBig, transport_manager: Bus, hostel_warden: BedDouble, parent: UsersRound, student: BookOpenCheck };

export function RolePicker() {
  const { enter } = useDemo();
  return <ul className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">{ROLES.map(([key, name, does]) => { const Icon = ROLE_ICONS[key]; return <li key={key}><button type="button" onClick={() => enter(key)} className="soft lift group flex h-full w-full items-center gap-4 rounded-xl border bg-card p-4 text-left focus-visible:ring-3 focus-visible:ring-ring/50 focus-visible:outline-none">
    <span className="grid size-10 shrink-0 place-items-center rounded-lg bg-secondary text-link"><Icon className="size-5" aria-hidden /></span><span className="flex-1"><b className="block font-semibold">{name}</b><span className="text-sm text-muted-foreground">{does}</span></span><ArrowRight className="size-4 text-muted-foreground transition-transform group-hover:translate-x-1" aria-hidden /></button></li>; })}</ul>;
}
