import { useQuery, useQueryClient } from "@tanstack/react-query";
import { motion } from "framer-motion";
import { Bell, CalendarDays, CheckCheck, ChevronDown, ChevronRight, ClipboardCheck, FlaskConical, LayoutDashboard, LogOut, Mail, Megaphone, Menu, PanelLeftClose, PanelLeftOpen, PenLine, Search, Settings, ShieldCheck, UserRound, type LucideIcon } from "lucide-react";
import { Suspense, useEffect, useState, type ReactNode } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { api, demo, schoolChoice, type Row } from "@/api";
import { Button } from "@/components/ui/button";
import { CommandDialog, CommandEmpty, CommandGroup, CommandInput, CommandItem, CommandList } from "@/components/ui/command";
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuLabel, DropdownMenuSeparator, DropdownMenuTrigger } from "@/components/ui/dropdown-menu";
import { Popover, PopoverContent, PopoverTrigger } from "@/components/ui/popover";
import { Sheet, SheetContent, SheetTitle } from "@/components/ui/sheet";
import { useMarkRead, type Message } from "@/features/notifications/Inbox";
import { REPORTS } from "@/features/reports/list";
import { todoLink, useTodo } from "@/features/todo/todo";
import { t } from "@/i18n";
import { groupOf, ICONS, NAV, ROLES } from "@/lib/catalog";
import { showTime, title, useCan, useDemo, useListInfo, useMeta, useRows, useYear } from "@/lib/core";
import { cn } from "@/lib/utils";
import { LanguageButton } from "./LanguageButton";
import { ThemeButton } from "./ThemeButton";
import { Choice } from "./form";
import { Act, Avatar, Load, Loading, None } from "./kit";

/** Modules whose page is the dashboard itself. */
export const HOME = new Set(["dashboard", "parent_portal", "student_portal", "teacher_portal"]);

type Item = { to: string; name: string; icon: LucideIcon; about?: string };
type Group = { name: string; icon: LucideIcon; items: Item[] };

function useMenu(): { top: Item[]; groups: Group[] } {
  const { modules } = useMeta();
  const can = useCan();
  const calendar = [useListInfo("events"), useListInfo("exam_papers")].some(Boolean);
  const top: Item[] = [{ to: "/dashboard", name: "Dashboard", icon: LayoutDashboard }, ...(calendar ? [{ to: "/calendar", name: "Calendar", icon: CalendarDays }] : [])];
  const shown = modules.filter((m) => !m.personal && !HOME.has(m.key));
  const groups = NAV.map((g) => ({ name: g.name, icon: g.icon, items: g.name === "Reports" ? (REPORTS.some((r) => can(r.module)) ? [{ to: "/reports", name: "Reports", icon: g.icon }] : [])
    : shown.filter((m) => groupOf(m.key) === g).sort((a, b) => g.keys.indexOf(a.key) - g.keys.indexOf(b.key)).map((m) => ({ to: `/m/${m.key}`, name: m.title, icon: ICONS[m.key] ?? ShieldCheck, about: m.about })) })).filter((g) => g.items.length);
  return { top, groups };
}

const row = "flex w-full items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition-colors focus-visible:ring-2 focus-visible:ring-white/70 focus-visible:outline-none";
const idle = "text-nav-text hover:bg-nav-hover hover:text-white", on = "bg-primary text-white";

function SideNav({ slim }: { slim?: boolean }) {
  const { top, groups } = useMenu();
  const { pathname } = useLocation();
  const go = useNavigate();
  const has = (g: Group) => g.items.some((i) => i.to === pathname);
  const [open, setOpen] = useState<string | null>(null);
  const current = groups.find(has)?.name ?? null;
  useEffect(() => { if (current) setOpen(current); }, [current]);
  const single = (i: Item) => <Link key={i.to} to={i.to} title={slim ? i.name : undefined} aria-label={slim ? i.name : undefined} aria-current={pathname === i.to ? "page" : undefined} className={cn(row, slim && "justify-center px-0", pathname === i.to ? on : idle)}><i.icon className="size-[18px] shrink-0" aria-hidden />{!slim && <span className="truncate">{i.name}</span>}</Link>;
  return <nav aria-label="Main" className="grid flex-1 grid-cols-1 content-start gap-0.5 overflow-x-hidden overflow-y-auto px-3 py-3 [scrollbar-color:var(--nav-line)_transparent] [scrollbar-width:thin]">
    {top.map(single)}
    {groups.map((g) => g.items.length === 1 ? single({ ...g.items[0], icon: g.icon, name: g.items[0].name.startsWith(g.name) ? g.name : g.items[0].name }) : slim ? (
      <DropdownMenu key={g.name} modal={false}><DropdownMenuTrigger title={g.name} aria-label={g.name} className={cn(row, "justify-center px-0", has(g) ? on : idle)}><g.icon className="size-[18px]" aria-hidden /></DropdownMenuTrigger>
        <DropdownMenuContent side="right" align="start"><DropdownMenuLabel>{g.name}</DropdownMenuLabel>{g.items.map((i) => <DropdownMenuItem key={i.to} onSelect={() => go(i.to)}><i.icon />{i.name}</DropdownMenuItem>)}</DropdownMenuContent></DropdownMenu>
    ) : <div key={g.name}>
      <button type="button" aria-expanded={open === g.name} onClick={() => setOpen(open === g.name ? null : g.name)} className={cn(row, has(g) ? "text-white" : idle)}><g.icon className="size-[18px] shrink-0" aria-hidden /><span className="flex-1 truncate text-left">{g.name}</span><ChevronDown className={cn("size-4 opacity-60 transition-transform", open !== g.name && "-rotate-90")} aria-hidden /></button>
      {open === g.name && <motion.ul initial={{ opacity: 0, height: 0 }} animate={{ opacity: 1, height: "auto" }} transition={{ duration: 0.16 }} className="ml-[21px] overflow-hidden border-l border-nav-line pl-2.5">{g.items.map((i) => (
        <li key={i.to} className="py-px"><Link to={i.to} aria-current={pathname === i.to ? "page" : undefined} className={cn("block truncate rounded-md px-3 py-1.5 text-[13px] transition-colors focus-visible:ring-2 focus-visible:ring-white/70 focus-visible:outline-none focus-visible:ring-inset", pathname === i.to ? "bg-primary font-medium text-white" : idle)}>{i.name}</Link></li>))}</motion.ul>}</div>)}
  </nav>;
}

function Brand({ slim, className }: { slim?: boolean; className?: string }) {
  const { school } = useMeta();
  const [failed, setFailed] = useState<string | null>(null);
  const logo = school?.logo_url && school.logo_url !== failed ? school.logo_url : null;
  return <Link to="/dashboard" aria-label="Dashboard" className={cn("flex h-16 shrink-0 items-center gap-3 border-b border-nav-line px-4 text-white", slim && "justify-center px-0", className)}><img src={logo ?? "/icon.svg"} alt="" onError={() => setFailed(logo)} className={cn("size-9", logo && "rounded-lg bg-white object-contain")} />
    {!slim && <span className="min-w-0 leading-tight"><span className="block truncate text-sm font-semibold">{school?.name ?? "All schools"}</span><span className="text-xs text-nav-text">EduSphere</span></span>}</Link>;
}

function Finder({ open, setOpen }: { open: boolean; setOpen: (o: boolean) => void }) {
  const { top, groups } = useMenu();
  const go = useNavigate();
  const [text, setText] = useState("");
  const q = text.trim(), people = q.length > 1;
  const students = useRows("students", { q, size: 5 }, people && open), staff = useRows("staff", { q, size: 4 }, people && open);
  const pick = (to: string) => { setOpen(false); setText(""); go(to); };
  const match = (i: Item) => !q || `${i.name} ${i.about ?? ""} ${t(i.name)}`.toLowerCase().includes(q.toLowerCase());
  const pages = groups.map((g) => ({ ...g, items: g.items.filter(match) })).filter((g) => g.items.length);
  return <CommandDialog open={open} onOpenChange={setOpen} title="Search" description="Search students, staff and pages" shouldFilter={false}><CommandInput placeholder="Search students, staff and pages" value={text} onValueChange={setText} /><CommandList className="max-h-[26rem]"><CommandEmpty>{students.loading || staff.loading ? "Searching…" : "Nothing matches."}</CommandEmpty>
    {people && students.items.length > 0 && <CommandGroup heading="Students">{students.items.map((s) => <CommandItem key={s.id} value={`s${s.id}`} onSelect={() => pick(`/people/students/${s.id}`)}><Avatar name={s.full_name} className="size-7" />{s.full_name}<span className="ml-auto text-muted-foreground">{s._labels?.section_id}</span></CommandItem>)}</CommandGroup>}
    {people && staff.items.length > 0 && <CommandGroup heading="Staff">{staff.items.map((s) => <CommandItem key={s.id} value={`t${s.id}`} onSelect={() => pick(`/people/staff/${s.id}`)}><Avatar name={s.full_name} photo={s._photo} className="size-7" />{s.full_name}<span className="ml-auto text-muted-foreground">{s.position}</span></CommandItem>)}</CommandGroup>}
    {top.some(match) && <CommandGroup heading="Home">{top.filter(match).map((i) => <CommandItem key={i.to} value={i.to} onSelect={() => pick(i.to)}><i.icon />{i.name}</CommandItem>)}</CommandGroup>}
    {pages.map((g) => <CommandGroup key={g.name} heading={g.name}>{g.items.map((i) => <CommandItem key={i.to} value={i.to} onSelect={() => pick(i.to)}><i.icon />{i.name}</CommandItem>)}</CommandGroup>)}</CommandList></CommandDialog>;
}

function Drop({ icon: Icon, label, count, children }: { icon: LucideIcon; label: string; count: number; children: (close: () => void) => ReactNode }) {
  const [open, setOpen] = useState(false);
  return <Popover open={open} onOpenChange={setOpen}><PopoverTrigger asChild><Button variant="ghost" size="icon" className="relative" title={label} aria-label={count ? `${label}, ${count} new` : label}><Icon />{count > 0 && <b className="absolute top-0.5 right-0.5 grid h-4 min-w-4 place-items-center rounded-full bg-red-700 px-1 text-[10px] text-white">{count > 99 ? "99+" : count}</b>}</Button></PopoverTrigger>
    <PopoverContent align="end" className="w-[min(23rem,92vw)] p-0">{children(() => setOpen(false))}</PopoverContent></Popover>;
}

const DropHead = ({ children, side }: { children: ReactNode; side?: ReactNode }) => <div className="flex min-h-12 items-center justify-between border-b px-4 py-2"><h2 className="font-semibold">{children}</h2>{side}</div>;

/** Work waiting for this person, and the latest school announcements. */
function Notifications() {
  const can = useCan();
  const { data } = useQuery({ queryKey: ["/dashboard"], queryFn: () => api.get<{ tasks: { module: string; count: number; text: string }[] }>("/dashboard"), enabled: can("dashboard") });
  const news = useRows("announcements", { size: 4 });
  const todo = useTodo(), tasks = [...(data?.tasks ?? []).map((x) => ({ ...x, to: `/m/${x.module}` })), ...todo.map((x) => ({ ...x, to: todoLink(x) }))];
  return <Drop icon={Bell} label="Notifications" count={tasks.length}>{(close) => <><DropHead>Notifications</DropHead><ul className="max-h-96 divide-y overflow-y-auto">
    {tasks.map((t) => <li key={t.text}><Link to={t.to} onClick={close} className="flex items-center gap-3 px-4 py-3 text-sm hover:bg-accent"><ClipboardCheck className="size-4 text-link" aria-hidden /><span className="flex-1 font-medium">{title(t.text)}</span><b className="tabular-nums">{t.count}</b></Link></li>)}
    {news.items.map((a) => <li key={a.id} className="flex gap-3 px-4 py-3 text-sm"><Megaphone className="mt-0.5 size-4 shrink-0 text-good" aria-hidden /><span><b className="font-medium" translate="no">{a.title}</b><span translate="no" className="line-clamp-2 text-muted-foreground">{a.body}</span></span></li>)}
    {!tasks.length && !news.items.length && <li className="px-4"><None>Nothing new.</None></li>}</ul></>}</Drop>;
}

function Messages() {
  const { unread, unread_chats = 0 } = useMeta();
  const can = useCan(), mark = useMarkRead();
  return <Drop icon={Mail} label="Messages" count={unread + unread_chats}>{(close) => <><DropHead side={unread > 0 && <Act size="sm" variant="ghost" onClick={mark}><CheckCheck />Mark all as read</Act>}>Messages</DropHead>
    {can("messages") && <Link to="/m/messages" onClick={close} className="flex items-center justify-between border-b px-4 py-3 text-sm font-medium text-link hover:bg-accent">Private messages{unread_chats > 0 && <b className="rounded-full bg-primary px-2 text-xs leading-5 text-white">{unread_chats}</b>}</Link>}
    <div className="max-h-96 overflow-y-auto px-4 py-1"><Load<Message[]> path="/inbox" rows={2}>{(items) => items.length ? <ul className="divide-y">{items.slice(0, 8).map((i) => <li key={i.id} className="py-3 text-sm"><p className="flex items-center gap-2 font-medium">{!i.read && <i className="size-2 shrink-0 rounded-full bg-primary" />}<span translate="no">{i.title}</span></p><p translate="no" className="line-clamp-2 text-muted-foreground">{i.body}</p><p className="mt-1 text-xs text-muted-foreground">{showTime(i.at)}</p></li>)}</ul> : <None>No messages yet.</None>}</Load></div>
    {can("notifications") && <div className="grid grid-flow-col border-t text-center text-sm font-medium"><Link to="/m/notifications" onClick={close} className="py-3 text-link hover:bg-accent">Open inbox</Link>{can("notifications", "create") && <Link to="/m/notifications?tab=Send" onClick={close} className="flex items-center justify-center gap-2 border-l py-3 text-link hover:bg-accent"><PenLine className="size-4" aria-hidden />Write message</Link>}</div>}</>}</Drop>;
}

function Crumbs() {
  const { pathname } = useLocation();
  const { modules } = useMeta();
  const [, kind, key] = pathname.split("/"), module = modules.find((m) => m.key === key);
  const trail: [string, string?][] = kind === "m" && module ? [[groupOf(key).name], [module.title]] : kind === "people" ? [[key === "staff" ? "Teachers and staff" : "Students", `/m/${key}`], ["Profile"]] : kind === "print" || kind === "report" ? [["Print"]] : kind === "id" ? [["Student ID check"]] : [[title(kind.replace("-", " "))]];
  if (trail.length > 1 && trail[0][0] === trail[1][0]) trail.shift();
  return <nav aria-label="Breadcrumb" className="min-w-0 text-sm"><ol className="flex items-center gap-1.5 whitespace-nowrap">{kind !== "dashboard" && <li className="flex items-center gap-1.5 text-muted-foreground max-xl:hidden"><Link to="/dashboard" className="hover:text-foreground hover:underline">Dashboard</Link><ChevronRight className="size-3.5" aria-hidden /></li>}
    {trail.map(([name, to], i) => { const last = i === trail.length - 1; return <li key={name} aria-current={last ? "page" : undefined} className={cn("flex min-w-0 items-center gap-1.5", last ? "font-semibold" : "text-muted-foreground max-md:hidden")}>{to ? <Link to={to} className="hover:text-foreground hover:underline">{name}</Link> : <span className="truncate">{name}</span>}{!last && <ChevronRight className="size-3.5" aria-hidden />}</li>; })}</ol></nav>;
}

function DemoBar() {
  const { role, enter, leave } = useDemo();
  if (!role) return null;
  return <div className="no-print flex items-center max-sm:flex-wrap gap-x-4 gap-y-2 border-b bg-amber-100 px-4 py-2 text-sm text-amber-950 sm:px-6 dark:bg-amber-950 dark:text-amber-100"><FlaskConical className="size-4 max-sm:hidden" aria-hidden /><p className="mr-auto"><b className="font-semibold">Demo.</b> Fictional school and people. Changes last until you reload.</p>
    <Choice label="View demo as" className="h-8 w-48 border-amber-900/30 bg-white text-foreground dark:bg-card" value={role} options={ROLES.map((r) => r[0])} names={Object.fromEntries(ROLES.map((r) => [r[0], r[1]]))} onChange={enter} />
    <Button size="sm" variant="outline" className="border-amber-900/30 bg-white text-foreground hover:bg-amber-50 dark:bg-card" onClick={leave}>Exit demo</Button></div>;
}

export function Shell({ children }: { children: ReactNode }) {
  const meta = useMeta();
  const { years, year, choose } = useYear();
  const client = useQueryClient();
  const go = useNavigate();
  const { leave } = useDemo();
  const { pathname } = useLocation();
  const [slim, setSlim] = useState(() => localStorage.getItem("slim") === "1");
  const [menu, setMenu] = useState(false);
  const [finder, setFinder] = useState(false);
  useEffect(() => { setMenu(false); scrollTo(0, 0); }, [pathname]);
  useEffect(() => { localStorage.setItem("slim", slim ? "1" : "0"); }, [slim]);
  useEffect(() => {
    const press = (e: KeyboardEvent) => { if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") { e.preventDefault(); setFinder((o) => !o); } };
    addEventListener("keydown", press);
    return () => removeEventListener("keydown", press);
  }, []);
  const signOut = async () => { if (demo.role()) return leave(); await api.post("/auth/logout").catch(() => {}); schoolChoice.set(""); go("/"); client.resetQueries(); };
  const yearPicker = (look: string) => years.length > 0 && <Choice label="Academic year" className={look} value={String(year?.id ?? "")} options={years.map((y: Row) => String(y.id))} names={Object.fromEntries(years.map((y) => [y.id, y.name]))} onChange={choose} />;
  return (
    <div className="flex min-h-dvh">
      <a href="#main" className="sr-only focus:not-sr-only focus:fixed focus:top-3 focus:left-3 focus:z-50 focus:rounded-lg focus:bg-card focus:p-3">Skip to content</a>
      <aside className={cn("no-print sticky top-0 hidden h-dvh shrink-0 flex-col bg-nav transition-[width] duration-200 lg:flex dark:border-r dark:border-nav-line", slim ? "w-[72px]" : "w-64")}>
        <Brand slim={slim} /><SideNav slim={slim} />
        <div className="border-t border-nav-line p-3"><button type="button" className={cn(row, idle, slim && "justify-center px-0")} aria-label={slim ? "Expand sidebar" : "Collapse sidebar"} onClick={() => setSlim(!slim)}>{slim ? <PanelLeftOpen className="size-[18px]" /> : <><PanelLeftClose className="size-[18px]" />Collapse</>}</button></div></aside>
      <Sheet open={menu} onOpenChange={setMenu}><SheetContent side="left" className="w-72 gap-0 border-nav-line bg-nav p-0 text-white" aria-describedby={undefined}><SheetTitle className="sr-only">Menu</SheetTitle><Brand className="pr-12" /><SideNav />{years.length > 0 && <div className="border-t border-nav-line p-3 text-foreground sm:hidden">{yearPicker("w-full")}</div>}</SheetContent></Sheet>
      <div className="flex min-w-0 flex-1 flex-col">
        <DemoBar />
        <header className="no-print sticky top-0 z-20 flex h-16 items-center gap-1 border-b bg-card px-3 sm:gap-2 sm:px-6">
          <Button variant="ghost" size="icon" className="lg:hidden" aria-label="Open menu" onClick={() => setMenu(true)}><Menu /></Button>
          <Crumbs /><span className="flex-1" />
          <Button variant="outline" className="w-44 justify-start bg-background font-normal text-muted-foreground max-md:hidden 2xl:w-64" onClick={() => setFinder(true)}><Search />Search<kbd className="ml-auto rounded border bg-card px-1.5 text-xs">Ctrl K</kbd></Button><Button variant="ghost" size="icon" className="md:hidden" aria-label="Search" onClick={() => setFinder(true)}><Search /></Button>
          {meta.user.role === "super_admin" && meta.schools.length > 0 && <Choice label="School" className="w-auto max-w-32 sm:max-w-52" empty="All schools" value={String(meta.school?.id ?? "")} options={meta.schools.map((s) => String(s.id))} names={Object.fromEntries(meta.schools.map((s) => [s.id, s.name]))} onChange={(v) => { schoolChoice.set(v); client.invalidateQueries(); }} />}
          {yearPicker("w-auto max-sm:hidden")}
          <LanguageButton /><ThemeButton /><Notifications /><Messages />
          <DropdownMenu modal={false}><DropdownMenuTrigger asChild><Button variant="ghost" className="h-11 gap-2.5 px-1.5" aria-label="Account menu"><Avatar name={meta.user.name} photo={meta.user.photo} /><span className="text-left leading-tight max-xl:hidden"><span className="block text-sm font-semibold">{meta.user.name}</span><span className="text-xs font-normal text-muted-foreground">{title(meta.user.role)}</span></span><ChevronDown className="opacity-50 max-xl:hidden" aria-hidden /></Button></DropdownMenuTrigger>
            <DropdownMenuContent align="end" className="w-56"><DropdownMenuLabel>{meta.user.name}<span className="block text-xs font-normal text-muted-foreground">{title(meta.user.role)}</span></DropdownMenuLabel><DropdownMenuSeparator />
              <DropdownMenuItem onSelect={() => go("/profile")}><UserRound />My profile</DropdownMenuItem><DropdownMenuItem onSelect={() => go("/profile?tab=security")}><ShieldCheck />Password and devices</DropdownMenuItem><DropdownMenuItem onSelect={() => go("/profile?tab=display")}><Settings />Display settings</DropdownMenuItem><DropdownMenuSeparator /><DropdownMenuItem onSelect={signOut}><LogOut />{demo.role() ? "Exit demo" : "Sign out"}</DropdownMenuItem></DropdownMenuContent></DropdownMenu>
        </header>
        <main id="main" className="mx-auto w-full max-w-[1520px] flex-1 p-4 sm:p-6 print:p-0">
          <motion.div key={pathname} initial={{ opacity: 0, y: 6 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.14 }}><Suspense fallback={<Loading />}>{children}</Suspense></motion.div></main>
      </div>
      <Finder open={finder} setOpen={setFinder} />
    </div>
  );
}
