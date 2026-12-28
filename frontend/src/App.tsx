import { useQuery, useQueryClient } from "@tanstack/react-query";
import { FileQuestion } from "lucide-react";
import { lazy, Suspense, useEffect } from "react";
import { Navigate, Route, Routes, useLocation, useNavigate, useParams, useSearchParams } from "react-router-dom";
import { api, ApiError, demo, type Meta } from "@/api";
import { Empty, PageHeader } from "@/app/kit";
import { RecordList } from "@/app/RecordList";
import { HOME, Shell } from "@/app/Shell";
import { Button } from "@/components/ui/button";
import { ICONS } from "@/lib/catalog";
import { MetaContext, useMeta, YearProvider } from "@/lib/core";
import { rememberSignIn } from "@/lib/tab";
import { cn } from "@/lib/utils";
import { Forgot, Register, Reset, SignIn } from "@/pages/Auth";
import { PANELS } from "@/pages/panels";
import { CheckId, FAMILY_HIDES, Progress, QuestionPaper } from "@/pages/classroom";
import { PrintPage, ReportCard } from "@/pages/Print";

const Landing = lazy(() => import("@/pages/Landing"));
const Dashboard = lazy(() => import("@/pages/Dashboards"));
const Calendar = lazy(() => import("@/pages/Calendar"));
const Reports = lazy(() => import("@/pages/Reports"));
const Person = lazy(() => import("@/pages/Person"));
const Demo = lazy(() => import("@/pages/Demo"));
const Profile = lazy(() => import("@/pages/Profile"));
const Splash = () => <div className="bg-background grid min-h-dvh place-items-center" role="status" aria-label="Loading"><img src="/icon.svg" alt="" className="size-16 animate-pulse" /></div>;

export default function App() {
  const client = useQueryClient();
  const go = useNavigate();
  const { pathname } = useLocation();
  const { data: meta, error, refetch } = useQuery({ queryKey: ["meta"], queryFn: () => api.get<Meta>("/meta") });
  useEffect(() => {
    const out = () => { if (client.getQueryData(["meta"])) client.resetQueries(); };
    window.addEventListener("signed-out", out);
    return () => window.removeEventListener("signed-out", out);
  }, [client]);

  useEffect(() => { if (meta && !demo.role()) rememberSignIn(); }, [meta]);

  if (error instanceof ApiError && error.status === 401) {
    const done = () => { if (pathname === "/login") go("/dashboard", { replace: true }); client.clear(); refetch(); };
    return <Suspense fallback={<Splash />}><Routes>
      <Route path="/" element={<Landing />} /><Route path="/register" element={<Register />} /><Route path="/forgot" element={<Forgot />} /><Route path="/reset" element={<Reset />} /><Route path="/demo" element={<Demo />} />
      <Route path="*" element={<SignIn onDone={done} />} /></Routes></Suspense>;
  }
  if (error) return <div className="bg-background grid min-h-dvh place-items-center p-5"><Empty action={<Button onClick={() => refetch()}>Try again</Button>}>{error.message}</Empty></div>;
  if (!meta) return <Splash />;
  if (pathname === "/demo") return <Suspense fallback={<Splash />}><Demo /></Suspense>;
  return <MetaContext value={meta}><YearProvider><Shell><Routes>
    <Route path="/dashboard" element={<Dashboard />} /><Route path="/calendar" element={<Calendar />} /><Route path="/profile" element={<Profile />} /><Route path="/reports" element={<Reports />} /><Route path="/people/:kind/:id" element={<Person />} />
    <Route path="/m/:key" element={<ModulePage />} /><Route path="/print/:kind/:id" element={<PrintPage />} /><Route path="/report/:id" element={<ReportCard />} />
    <Route path="/progress/:id" element={<Progress />} /><Route path="/question-paper/:id" element={<QuestionPaper />} /><Route path="/id/:code" element={<CheckId />} />
    <Route path="*" element={<Navigate to="/dashboard" replace />} /></Routes></Shell></YearProvider></MetaContext>;
}

function ModulePage() {
  const { key = "" } = useParams();
  const [params, setParams] = useSearchParams();
  const { modules, school, user } = useMeta();
  const family = user.role === "parent" || user.role === "student";
  if (HOME.has(key)) return <Navigate to="/dashboard" replace />;
  const module = modules.find((m) => m.key === key && !m.personal);
  if (!module) return <Empty icon={FileQuestion}>This page doesn't exist, or your role can't open it.</Empty>;
  const panels = (PANELS[key] ?? []).filter((p) => (!p.needs || module.actions.includes(p.needs)) && (!p.roles || p.roles.includes(user.role)) && !p.not?.includes(user.role)).map((p) => ({ id: p.name, name: p.name, first: p.first, body: <p.view /> }));
  const lists = module.lists.filter((l) => l.tab && !(family && FAMILY_HIDES.has(l.key))).map((l) => ({ id: l.key, name: l.title, first: false, body: <RecordList key={`${l.key}-${school?.id}`} module={module} list={l} /> }));
  const tabs = [...panels.filter((p) => p.first), ...lists, ...panels.filter((p) => !p.first)];
  const tab = tabs.find((t) => t.id === params.get("tab")) ?? (params.get("new") ? tabs.find((t) => lists.includes(t as any)) : undefined) ?? tabs[0];
  return <>
    <PageHeader icon={ICONS[key]} heading={module.title} about={module.about} />
    {tabs.length > 1 && <div className="no-print mb-5 flex gap-1 overflow-x-auto rounded-xl bg-muted p-1 sm:w-fit" role="tablist">{tabs.map((t) => (
      <button key={t.id} role="tab" aria-selected={t === tab} onClick={() => setParams({ tab: t.id }, { replace: true })} className={cn("shrink-0 rounded-lg px-4 py-2 text-sm font-semibold transition-colors focus-visible:ring-3 focus-visible:ring-ring/50 focus-visible:outline-none", t === tab ? "bg-card text-foreground shadow-sm" : "text-muted-foreground hover:text-foreground")}>{t.name}</button>))}</div>}
    <div key={`${key}-${tab?.id}`} role={tabs.length > 1 ? "tabpanel" : undefined}>{tab?.body ?? <Empty>Nothing to show here.</Empty>}</div></>;
}
