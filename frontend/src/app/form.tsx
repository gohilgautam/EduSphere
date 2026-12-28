import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { AnimatePresence, motion } from "framer-motion";
import { ArrowLeft, ArrowRight, CalendarDays, Camera, Check, ChevronsUpDown, Eye, EyeOff, Loader2, Paperclip, X } from "lucide-react";
import { useId, useRef, useState, type FormEvent, type ReactNode } from "react";
import { api, query, type Field, type List, type Row } from "@/api";
import { LogoImage } from "./kit";
import { Button } from "@/components/ui/button";
import { Calendar } from "@/components/ui/calendar";
import { Command, CommandEmpty, CommandInput, CommandItem, CommandList } from "@/components/ui/command";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Popover, PopoverContent, PopoverTrigger } from "@/components/ui/popover";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Switch } from "@/components/ui/switch";
import { Textarea } from "@/components/ui/textarea";
import { shrink } from "@/lib/picture";
import { dayKey, labelOf, showDate, showTime, title, useMeta, useRun } from "@/lib/core";
import { cn } from "@/lib/utils";

export type FormField = Omit<Partial<Field>, "type"> & { name: string; label: string; type: Field["type"] | "password" | "email" | "tel"; min?: number;
  /** Readable names for the choices. */ names?: Record<string, string>;
  /** Other fields to empty when this one changes. */ clears?: string[];
  /** For a linked record: the school to search in, or null while none is chosen. */ school?: (values: Values) => string | null;
  /** For a linked record: where to search, instead of the list named in `ref`. */ source?: string;
  /** For a linked record: the name to show for `default`. */ defaultLabel?: string;
};
type Values = Record<string, any>;

/** Search-as-you-type picker for a linked record. */
export function Picker({ list, value, label, onChange, id, invalid, className, school, source = `/r/${list}/options` }: {
  source?: string; list: string; value: number | null; label?: string; onChange: (id: number | null, label?: string) => void; id?: string; invalid?: boolean; className?: string; school?: string | null;
}) {
  const [open, setOpen] = useState(false);
  const [text, setText] = useState("");
  const [picked, setPicked] = useState(label);
  const { data, error } = useQuery({
    queryKey: ["options", source, text, ...(school ? [school] : [])], queryFn: () => api.get<{ id: number; label: string }[]>(`${source}${query({ q: text })}`, school ?? undefined),
    enabled: open, placeholderData: keepPreviousData,
  });
  return (
    <div className={cn("flex min-w-0 gap-1", className)}>
      <Popover open={open} onOpenChange={(o) => { setOpen(o); if (!o) setText(""); }} modal>
        <PopoverTrigger asChild>
          <Button id={id} type="button" variant="outline" role="combobox" disabled={school === null} aria-expanded={open} aria-invalid={invalid} className="min-w-0 flex-1 justify-between font-normal">
            <span className={cn("truncate", !value && "text-muted-foreground")}>{value ? picked ?? `#${value}` : school === null ? "Choose a school first" : "Search and choose"}</span><ChevronsUpDown className="opacity-50" aria-hidden /></Button>
        </PopoverTrigger>
        <PopoverContent className="w-[min(20rem,85vw)] p-0" align="start">
          <Command shouldFilter={false}>
            <CommandInput placeholder="Type to search" value={text} onValueChange={setText} />
            <CommandList>
              <CommandEmpty>{error ? error.message : data ? "Nothing found" : "Loading"}</CommandEmpty>
              {data?.map((o) => <CommandItem key={o.id} value={String(o.id)} onSelect={() => { onChange(o.id, o.label); setPicked(o.label); setOpen(false); }}>
                <Check className={cn("size-4", o.id !== value && "opacity-0")} aria-hidden />{o.label}</CommandItem>)}
            </CommandList>
          </Command>
        </PopoverContent>
      </Popover>
      {value !== null && <Button type="button" variant="ghost" size="icon" aria-label="Clear choice" onClick={() => onChange(null)}><X /></Button>}
    </div>
  );
}

/** A select that can also be empty. */
export function Choice({ value, onChange, options, empty, id, label, invalid, className, names }: {
  value: string; onChange: (v: string) => void; options: string[]; empty?: string; id?: string; label?: string; invalid?: boolean; className?: string; names?: Record<string, string>;
}) {
  return (
    <Select value={value || (empty ? "__none" : "")} onValueChange={(v) => onChange(v === "__none" ? "" : v)}>
      <SelectTrigger id={id} aria-label={label} aria-invalid={invalid} className={cn("w-full bg-card", className)}><SelectValue placeholder="Choose" /></SelectTrigger>
      <SelectContent>{empty && <SelectItem value="__none">{empty}</SelectItem>}{options.map((o) => <SelectItem key={o} value={o}>{names?.[o] ?? title(o)}</SelectItem>)}</SelectContent>
    </Select>
  );
}

export function PasswordInput(props: React.ComponentProps<typeof Input>) {
  const [show, setShow] = useState(false);
  return (
    <div className="relative"><Input {...props} type={show ? "text" : "password"} className={cn("pr-10", props.className)} />
      <button type="button" aria-label={show ? "Hide password" : "Show password"} className="absolute inset-y-0 right-0 grid w-10 place-items-center rounded-r-md text-muted-foreground hover:text-foreground" onClick={() => setShow(!show)}>{show ? <EyeOff className="size-4" /> : <Eye className="size-4" />}</button></div>
  );
}

/** A date chosen from a calendar, with quick month and year menus for birthdays. */
export function DatePicker({ value, onChange, id, label, invalid, max, className }: { value: string | null; onChange: (v: string | null) => void; id?: string; label?: string; invalid?: boolean; max?: string; className?: string }) {
  const [open, setOpen] = useState(false);
  const day = value ? new Date(`${value.slice(0, 10)}T00:00`) : undefined, year = new Date().getFullYear();
  return <Popover open={open} onOpenChange={setOpen} modal>
    <PopoverTrigger asChild><Button id={id} type="button" variant="outline" aria-label={label ? `${label}: ${value ? showDate(value) : "choose a date"}` : undefined} aria-invalid={invalid} className={cn("w-full justify-start bg-card font-normal", !value && "text-muted-foreground", className)}><CalendarDays className="opacity-60" aria-hidden />{value ? showDate(value) : "Choose a date"}</Button></PopoverTrigger>
    <PopoverContent className="w-auto p-3" align="start"><Calendar mode="single" captionLayout="dropdown" startMonth={new Date(year - 80, 0)} endMonth={new Date(year + 6, 11)} selected={day} defaultMonth={day} disabled={max ? { after: new Date(`${max}T00:00`) } : undefined}
      onSelect={(d) => { onChange(d ? dayKey(d) : null); setOpen(false); }} /></PopoverContent></Popover>;
}

function FileInput({ id, value, name, onChange }: { id: string; value: number | null; name?: string; onChange: (id: number | null) => void }) {
  const run = useRun();
  const ref = useRef<HTMLInputElement>(null);
  const [shown, setShown] = useState(name);
  const [busy, setBusy] = useState(false);
  return (
    <div className="flex items-center gap-3">
      <input ref={ref} type="file" hidden onChange={async (e) => {
        const f = e.target.files?.[0];
        e.target.value = "";
        if (!f) return;
        setBusy(true);
        await run(async () => { const r = await api.upload<{ id: number; name: string }>("/files", f); setShown(r.name); onChange(r.id); });
        setBusy(false);
      }} />
      <Button id={id} type="button" variant="outline" disabled={busy} onClick={() => ref.current?.click()}>{busy ? <Loader2 className="animate-spin" /> : <Paperclip />}{value ? "Replace file" : "Attach file"}</Button>
      <span className="min-w-0 truncate text-sm text-muted-foreground">{value ? shown ?? "File attached" : "Up to 5 MB"}</span>
    </div>
  );
}

/** Choose a picture, shrink it, and send it to `path`. */
export function PictureButton({ id, path, size, square, done, children, onSent }: { id?: string; path: string; size: number; square?: boolean; done?: string; children: ReactNode; onSent?: (url: string) => void }) {
  const run = useRun();
  const ref = useRef<HTMLInputElement>(null);
  const [busy, setBusy] = useState(false);
  return <>
    <input ref={ref} type="file" accept="image/png,image/jpeg,image/webp" hidden onChange={async (e) => {
      const f = e.target.files?.[0];
      e.target.value = "";
      if (!f) return;
      setBusy(true);
      await run(async () => { const r = await api.upload<{ url: string }>(path, await shrink(f, size, square)); onSent?.(r.url); }, done);
      setBusy(false);
    }} />
    <Button id={id} type="button" variant="outline" disabled={busy} onClick={() => ref.current?.click()}>{busy ? <Loader2 className="animate-spin" /> : <Camera />}{children}</Button></>;
}

const LogoInput = ({ id, value, onChange }: { id: string; value: string | null; onChange: (url: string | null) => void }) => (
  <div className="flex flex-wrap items-center gap-3">{value && <LogoImage src={value} />}
    <PictureButton id={id} path="/pictures" size={400} onSent={onChange}>{value ? "Change logo" : "Upload logo"}</PictureButton>
    {value && <Button type="button" variant="ghost" onClick={() => onChange(null)}>Remove</Button>}</div>
);

const localInput = (iso: string) => {
  const d = new Date(iso);
  return new Date(d.getTime() - d.getTimezoneOffset() * 60000).toISOString().slice(0, 16);
};

function Control({ f, id, v, set, labels, invalid, school }: { school?: string | null; f: FormField; id: string; v: any; set: (v: any, label?: string) => void; labels: Record<string, string>; invalid: boolean }) {
  const common = { id, "aria-invalid": invalid, "aria-describedby": `${id}-note` };
  if (f.name === "logo_url") return <LogoInput id={id} value={v || null} onChange={set} />;
  switch (f.type) {
    case "text": return <Textarea {...common} rows={4} value={v ?? ""} onChange={(e) => set(e.target.value)} />;
    case "choice": return <Choice id={id} invalid={invalid} value={v ?? ""} options={f.choices!} names={f.names} empty={f.required ? undefined : "None"} onChange={(x) => set(x || null)} />;
    case "ref": return <Picker key={school} school={school} source={f.source} id={id} invalid={invalid} list={f.ref!} value={v ?? null} label={labels[f.name]} onChange={set} />;
    case "file": return <FileInput id={id} value={v ?? null} name={labels[f.name]} onChange={set} />;
    case "bool": return <Switch id={id} checked={!!v} onCheckedChange={set} />;
    case "int": case "decimal": return <Input {...common} type="number" inputMode="decimal" step={f.type === "int" ? 1 : 0.01} value={v ?? ""} onChange={(e) => set(e.target.value === "" ? null : Number(e.target.value))} />;
    case "date": return <DatePicker id={id} invalid={invalid} value={v ?? null} onChange={set} />;
    case "datetime": { const [d, t] = v ? localInput(v).split("T") : [null, "09:00"]; const join = (day: string | null, time: string) => set(day ? new Date(`${day}T${time || "09:00"}`).toISOString() : null);
      return <div className="flex gap-2"><DatePicker id={id} invalid={invalid} value={d} onChange={(x) => join(x, t)} /><Input type="time" aria-label={`${f.label} time`} className="w-32 shrink-0" disabled={!d} value={d ? t : ""} onChange={(e) => join(d, e.target.value)} /></div>; }
    case "password": return <PasswordInput {...common} autoComplete={f.name.includes("current") ? "current-password" : "new-password"} value={v ?? ""} onChange={(e) => set(e.target.value)} />;
    default: return <Input {...common} type={f.type === "string" ? "text" : f.type} value={(f.type === "time" ? v?.slice(0, 5) : v) ?? ""} onChange={(e) => set(e.target.value)} />;
  }
}

function reviewed(f: FormField, v: any, labels: Record<string, string>): ReactNode {
  if (v === null || v === undefined || v === "") return <span className="text-muted-foreground">Not filled in</span>;
  if (f.name === "logo_url") return <LogoImage src={v} />;
  return f.type === "bool" ? (v ? "Yes" : "No") : f.type === "ref" || f.type === "file" ? labels[f.name] ?? "Chosen" : f.type === "choice" ? f.names?.[v] ?? title(v)
    : f.type === "date" ? showDate(v) : f.type === "datetime" ? showTime(v) : f.type === "password" ? "••••••••" : String(v);
}

export type Step = { name: string; fields: FormField[] };
/** Longer "add" forms become: the essentials, optional details, then a review. */
export function stepsFor(fields: FormField[], editing: boolean): Step[] {
  const must = fields.filter((f) => f.required), rest = fields.filter((f) => !f.required);
  if (editing || fields.length < 7 || !must.length || !rest.length) return [{ name: "", fields }];
  return [{ name: "Essentials", fields: must }, { name: "More details", fields: rest }];
}

export function SmartForm({ fields, steps, initial, submit, onSubmit }: {
  fields?: FormField[]; steps?: Step[]; initial?: Row; submit: string; onSubmit: (values: Values) => Promise<unknown>;
}) {
  const pages = steps ?? stepsFor(fields!, !!initial);
  const all = pages.flatMap((p) => p.fields);
  const review = pages.length > 1;
  const names = review ? [...pages.map((p) => p.name), "Review"] : [];
  const [values, setValues] = useState<Values>(() => Object.fromEntries(all.map((f) => [f.name, initial ? initial[f.name] : f.default ?? (f.type === "bool" ? false : null)])));
  const [labels, setLabels] = useState<Record<string, string>>(() => initial?._labels ?? Object.fromEntries(all.flatMap((f) => f.defaultLabel ? [[f.name, f.defaultLabel]] : [])));
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [at, setAt] = useState(0);
  const [busy, setBusy] = useState(false);
  const base = useId();
  const top = useRef<HTMLFormElement>(null);

  const check = (list: FormField[]) => {
    const found: Record<string, string> = {};
    for (const f of list) {
      const v = values[f.name], blank = v === null || v === undefined || (typeof v === "string" && !v.trim());
      if (f.required && blank) found[f.name] = ["choice", "ref"].includes(f.type) ? "Choose an option." : `Enter ${f.label.toLowerCase()}.`;
      else if (!blank && f.min && String(v).trim().length < f.min) found[f.name] = `Use at least ${f.min} characters.`;
      else if (!blank && f.type === "email" && !/^\S+@\S+\.\S+$/.test(v)) found[f.name] = "Enter an email address like name@example.com.";
    }
    setErrors(found);
    const first = Object.keys(found)[0];
    if (first) document.getElementById(`${base}-${first}`)?.focus();
    return !first;
  };
  const go = async (e: FormEvent) => {
    e.preventDefault();
    e.stopPropagation();
    if (review && at < pages.length) { if (check(pages[at].fields)) setAt(at + 1); return; }
    if (!review && !check(all)) return;
    const out: Values = {};
    for (const f of all) {
      const v = values[f.name] === "" ? null : values[f.name] ?? null;
      if (initial ? v !== (initial[f.name] ?? null) : v !== null) out[f.name] = v;
    }
    setBusy(true);
    try { await onSubmit(out); } finally { setBusy(false); }
  };

  return (
    <form ref={top} noValidate onSubmit={go} className="grid gap-5">
      {review && <ol className="flex items-center gap-2" aria-label="Steps">{names.map((n, i) => (
        <li key={n} aria-current={i === at ? "step" : undefined} className="flex flex-1 items-center gap-2 last:flex-none">
          <span className={cn("grid size-7 shrink-0 place-items-center rounded-full text-xs font-bold transition-colors", i <= at ? "bg-primary text-white" : "bg-muted text-muted-foreground")}>{i < at ? <Check className="size-4" /> : i + 1}</span>
          <span className={cn("text-sm font-medium whitespace-nowrap", i !== at && "sr-only")}>{n}</span>
          {i < names.length - 1 && <i className={cn("h-0.5 flex-1 rounded", i < at ? "bg-primary" : "bg-border")} />}</li>))}</ol>}
      <AnimatePresence mode="wait" initial={false}>
        <motion.div key={at} initial={{ opacity: 0, x: 16 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0, x: -16 }} transition={{ duration: 0.16 }}>
          {review && at === pages.length ? (
            <dl className="divide-y rounded-xl border px-4">{all.map((f) => <div key={f.name} className="grid grid-cols-2 gap-4 py-2 text-sm"><dt className="text-muted-foreground">{f.label}</dt><dd className="min-w-0 font-medium break-words">{reviewed(f, values[f.name], labels)}</dd></div>)}</dl>
          ) : (
            <div className="grid gap-4 sm:grid-cols-2">{pages[at].fields.map((f) => {
              const id = `${base}-${f.name}`, wide = f.type === "text" || f.type === "file" || pages[at].fields.length < 4;
              return (
                <div key={f.name} className={cn("grid content-start gap-1.5", wide && "sm:col-span-2")}>
                  <Label htmlFor={id}>{f.label}{!f.required && f.type !== "bool" && <span className="font-normal text-muted-foreground"> (optional)</span>}</Label>
                  <Control f={f} id={id} school={f.school?.(values)} v={values[f.name]} labels={labels} invalid={!!errors[f.name]}
                    set={(v, l) => { setValues((x) => ({ ...x, ...Object.fromEntries((f.clears ?? []).map((n) => [n, null])), [f.name]: v })); if (l) setLabels((x) => ({ ...x, [f.name]: l })); if (errors[f.name]) setErrors(({ [f.name]: _, ...r }) => r); }} />
                  <p id={`${id}-note`} className={cn("text-xs empty:hidden", errors[f.name] ? "font-medium text-bad" : "text-muted-foreground")}>{errors[f.name] ?? f.help}</p>
                </div>);
            })}</div>)}
        </motion.div>
      </AnimatePresence>
      <footer className="flex justify-end gap-2">
        {at > 0 && <Button type="button" variant="outline" onClick={() => setAt(at - 1)}><ArrowLeft />Back</Button>}
        <Button type="submit" disabled={busy}>{busy && <Loader2 className="animate-spin" />}{review && at < pages.length ? <>Next<ArrowRight /></> : submit}</Button>
      </footer>
    </form>
  );
}

/** The fields this person can fill in for a list. Optional links they can't search are left out. */
/** The fields a form may change. "Super admin" can't be given to an account; `row` keeps it for someone who already has it. */
export function useEditable(list: List, row?: Row): FormField[] {
  const { modules, user } = useMeta();
  const reachable = new Set(modules.flatMap((m) => m.lists.map((l) => l.key)));
  // Families can't search every student or subject, so they choose from their own.
  const own = (f: Field): FormField => f.ref === "students" && user.role === "parent" ? { ...f, label: "Child", required: true, help: null, source: "/my/students/options" }
    : f.ref === "subjects" && !reachable.has("subjects") ? { ...f, source: "/my/subjects/options" } : f;
  const mine = (f: Field) => f.ref === "students" && user.role === "student";
  return list.fields.filter((f) => !mine(f)).map(own).filter((f) => !f.readonly && !!f.source || !f.readonly && !(f.type === "ref" && !f.required && !reachable.has(f.ref!))).map((f) => ({ ...f, label: labelOf(f as Field),
    choices: list.key === "users" && f.name === "role" && row?.role !== "super_admin" ? f.choices!.filter((c) => c !== "super_admin") : f.choices }));
}
export const singular = (s: string) => s.replace(/ies$/, "y").replace(/zzes$/, "z").replace(/(ss|us|ch|sh)es$/, "$1").replace(/([^sui])s$/, "$1").toLowerCase();
