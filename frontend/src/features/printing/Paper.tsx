/** The sheet of paper that printed pages are drawn on. */
import { ArrowLeft, Printer } from "lucide-react";
import type { ReactNode } from "react";
import { useNavigate } from "react-router-dom";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";

export const Bar = () => { const go = useNavigate(); return <div className="no-print mb-5 flex justify-between"><Button variant="outline" onClick={() => go(-1)}><ArrowLeft />Back</Button><Button onClick={() => print()}><Printer />Print or save as PDF</Button></div>; };

/** Always light, because it represents paper. */
export const Paper = ({ children, card }: { children: ReactNode; card?: boolean }) => <article className={cn("soft mx-auto rounded-2xl border border-slate-200 bg-white text-slate-900 print:border-0 print:shadow-none", card ? "max-w-sm p-6 print:border" : "max-w-3xl p-6 sm:p-10")}>{children}</article>;

export const Head = ({ name, about, logo }: { name?: string; about?: string; logo?: string | null }) => <header className="mb-6 flex items-center gap-4 border-b-4 border-blue-700 pb-4">{logo && <img src={logo} alt="" className="h-14" />}<div><p className="text-xl font-bold">{name}</p>{about && <p className="text-sm text-slate-600">{about}</p>}</div></header>;
export const Pairs = ({ items }: { items: [string, ReactNode][] }) => <dl className="my-5 divide-y divide-slate-200">{items.map(([k, v]) => <div key={k} className="grid grid-cols-2 gap-4 py-2"><dt className="text-slate-600">{k}</dt><dd className="font-medium">{v}</dd></div>)}</dl>;
