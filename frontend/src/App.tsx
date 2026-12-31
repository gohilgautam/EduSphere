import { useQuery, useQueryClient } from "@tanstack/react-query";
import { lazy, Suspense, useEffect } from "react";
import { Navigate, Route, Routes, useLocation, useNavigate } from "react-router-dom";
import { api, ApiError, demo, type Meta } from "@/api";
import { Shell } from "@/app/Shell";
import { Empty } from "@/app/kit";
import { Button } from "@/components/ui/button";
import { Forgot } from "@/features/auth/Forgot";
import { Register } from "@/features/auth/Register";
import { Reset } from "@/features/auth/Reset";
import { SignIn } from "@/features/auth/SignIn";
import { CheckId } from "@/features/certificates/CheckId";
import { PrintPage } from "@/features/printing/PrintPage";
import { QuestionPaper } from "@/features/quizzes/QuestionPaper";
import { ModulePage } from "@/features/records/ModulePage";
import { Progress } from "@/features/results/Progress";
import { ReportCard } from "@/features/results/ReportCard";
import { MetaContext, YearProvider } from "@/lib/core";
import { rememberSignIn } from "@/lib/tab";

const Landing = lazy(() => import("@/features/landing/Landing"));
const Dashboard = lazy(() => import("@/features/dashboard/Dashboard"));
const Calendar = lazy(() => import("@/features/calendar/Calendar"));
const Reports = lazy(() => import("@/features/reports/Reports"));
const Person = lazy(() => import("@/features/people/Person"));
const Demo = lazy(() => import("@/features/demo/Demo"));
const Profile = lazy(() => import("@/features/profile/Profile"));
const Splash = () => <div className="bg-background grid min-h-dvh place-items-center" role="status" aria-label="Loading"><img src="/icon.svg" alt="" className="size-16 animate-pulse" /></div>;

/** Backups are made on the server with `python -m app.cli backup`, so the app has no page for them. */
const withoutBackup = (meta: Meta): Meta => ({ ...meta, modules: meta.modules.filter((m) => m.key !== "backup") });

export default function App() {
  const client = useQueryClient();
  const go = useNavigate();
  const { pathname } = useLocation();
  const { data: meta, error, refetch } = useQuery({ queryKey: ["meta"], queryFn: () => api.get<Meta>("/meta"), select: withoutBackup });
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
