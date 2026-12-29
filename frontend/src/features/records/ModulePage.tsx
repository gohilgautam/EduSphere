/** One module: its lists and its own screens, as tabs. */
import { FileQuestion } from "lucide-react";
import { Navigate, useParams, useSearchParams } from "react-router-dom";
import { HOME } from "@/app/Shell";
import { Empty, PageHeader } from "@/app/kit";
import { FAMILY_HIDES, PANELS } from "@/features/panels";
import { ICONS } from "@/lib/catalog";
import { useMeta } from "@/lib/core";
import { cn } from "@/lib/utils";
import { RecordList } from "./RecordList";

export function ModulePage() {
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
