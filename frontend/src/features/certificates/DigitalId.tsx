/** A student's digital ID card. */
import { IdCard } from "lucide-react";
import type { Row } from "@/api";
import { Load } from "@/app/kit";
import { showDate, useMeta } from "@/lib/core";

export function DigitalId() {
  const { school } = useMeta();
  return <Load<Row> path="/id-card">{(c) => <article className="soft mx-auto max-w-sm overflow-hidden rounded-3xl border bg-white text-slate-900"><header className="flex items-center gap-3 bg-[#0c1b36] p-5 text-white">{school?.logo_url && <img src={school.logo_url} alt="" className="size-10 rounded-lg bg-white object-contain" />}<div><p className="font-semibold" translate="no">{school?.name}</p><p className="text-sm text-slate-200">Student ID</p></div></header>
    <div className="grid justify-items-center gap-1 p-6 text-center">{c.photo ? <img src={c.photo} alt="" className="size-24 rounded-full object-cover" /> : <span className="grid size-24 place-items-center rounded-full bg-slate-100 text-slate-500"><IdCard className="size-10" aria-hidden /></span>}
      <h2 className="mt-3 text-xl font-bold" translate="no">{c.name}</h2><p className="text-slate-600" translate="no">{[c.section, c.number].filter(Boolean).join(", ")}</p>
      <p className="text-sm text-slate-600">{c.date_of_birth && <>Born {showDate(c.date_of_birth)}</>}{c.blood_group && <span className="ml-3">Blood group {c.blood_group}</span>}</p>
      <img src={c.qr} alt="QR code that staff can scan" className="mt-4 size-44" /><p className="text-xs text-slate-500">Staff scan this code and sign in to confirm the card.</p></div></article>}</Load>;
}
