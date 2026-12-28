/** Screens shared by teachers, parents and students: messages, meetings, consent, quizzes, cover, planner, clubs, badges and ID cards. */
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowLeft, Award, BookOpen, CalendarCheck, CalendarClock, CalendarDays, Check, ClipboardList, Clock, FileText, IdCard, ListChecks, MessagesSquare, PartyPopper, Printer, Send, ShieldCheck, TrendingDown, TrendingUp, UsersRound, type LucideIcon } from "lucide-react";
import { useEffect, useRef, useState, type ComponentType, type ReactNode } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { api, query, type Row } from "@/api";
import { Trend } from "@/app/charts";
import { Choice, DatePicker, SmartForm, type FormField } from "@/app/form";
import { Act, Avatar, Empty, Facts, Grid, Hint, Line, Load, Modal, None, Panel, Records, Rows, Status } from "@/app/kit";
import { Button } from "@/components/ui/button";
import { Checkbox } from "@/components/ui/checkbox";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { t } from "@/i18n";
import { showDate, showTime, title, useMeta, useRun } from "@/lib/core";
import { cn } from "@/lib/utils";

const hm = (v: string) => v.slice(0, 5);
const Name = ({ children }: { children: ReactNode }) => <span className="font-semibold" translate="no">{children}</span>;
const CHILD: FormField = { name: "student_id", label: "Child", type: "ref", ref: "students", source: "/my/students/options", required: true };

// --- What is waiting ---
export type Todo = { module: string; count: number; text: string; tab: string | null };
export const TODO_ROLES = ["teacher", "parent", "student"];
export const todoLink = (x: Todo) => `/m/${x.module}${x.tab ? `?tab=${x.tab}` : ""}`;
export const Waiting = () => <Panel heading="Waiting for you"><Load<Todo[]> path="/todo" rows={2}>{(items) => !items.length ? <None>You're up to date.</None> : <Rows>{items.map((x) => (
  <Line key={x.text} icon={ListChecks} main={<Link to={todoLink(x)} className="hover:underline">{title(x.text)}</Link>}><b className="tabular-nums">{x.count}</b></Line>))}</Rows>}</Load></Panel>;

// --- Messages ---
type Contact = { id: number; name: string; about: string; photo?: string; unread: number; last: string | null; at: string | null; can_write: boolean };
type Chat = { id: number; mine: boolean; body: string; at: string; read: boolean };

function Conversation({ person, back }: { person: Contact; back: () => void }) {
  const client = useQueryClient(), run = useRun();
  const [text, setText] = useState("");
  const end = useRef<HTMLDivElement>(null);
  const { data, error } = useQuery({ queryKey: ["chat", person.id], queryFn: () => api.get<Chat[]>(`/chat/${person.id}`), refetchInterval: 10_000 });
  const last = data?.at(-1)?.id;
  useEffect(() => { end.current?.scrollIntoView({ block: "nearest" }); }, [last]);
  // Opening a conversation marks it as read, so the counts elsewhere need refreshing.
  useEffect(() => { if (data && person.unread) { void client.invalidateQueries({ queryKey: ["/chat"] }); void client.invalidateQueries({ queryKey: ["meta"] }); void client.invalidateQueries({ queryKey: ["/todo"] }); } }, [last, !!data]);
  const send = async () => { if (text.trim() && await run(() => api.post(`/chat/${person.id}`, { body: text.trim() }))) setText(""); };
  return <div className="flex h-[min(70dvh,42rem)] flex-col">
    <header className="flex items-center gap-3 border-b p-4"><Button variant="ghost" size="icon" className="md:hidden" aria-label="Back to people" onClick={back}><ArrowLeft /></Button><Avatar name={person.name} photo={person.photo} />
      <div className="min-w-0"><h2 className="truncate font-semibold" translate="no">{person.name}</h2><p className="truncate text-sm text-muted-foreground" translate="no">{person.about}</p></div></header>
    <div className="flex-1 space-y-3 overflow-y-auto p-4" role="log" aria-label="Conversation">{error ? <None>{error.message}</None> : data && !data.length ? <None>No messages yet. Say hello.</None> : data?.map((m) => (
      <div key={m.id} className={cn("w-fit max-w-[85%] rounded-2xl px-4 py-2.5", m.mine ? "ml-auto bg-primary text-white" : "bg-muted")}><p className="break-words whitespace-pre-wrap" translate="no">{m.body}</p>
        <p className={cn("mt-1 text-xs", m.mine ? "text-white/80" : "text-muted-foreground")}>{showTime(m.at)}{m.mine && m.read && <span className="ml-2">Read</span>}</p></div>))}<div ref={end} /></div>
    {person.can_write ? <form className="flex items-end gap-2 border-t p-3" onSubmit={(e) => { e.preventDefault(); void send(); }}>
      <Textarea rows={2} className="max-h-40 min-h-11 flex-1" aria-label="Message" placeholder="Write a message" maxLength={4000} value={text} onChange={(e) => setText(e.target.value)} />
      <Act disabled={!text.trim()} onClick={send}><Send />Send</Act></form> : <p className="border-t p-4 text-sm text-muted-foreground">You can no longer write to this person.</p>}</div>;
}
function ChatPage() {
  const { user } = useMeta();
  const run = useRun();
  const [open, setOpen] = useState<number | null>(null);
  const [q, setQ] = useState("");
  const [group, setGroup] = useState(false);
  return <>{user.role === "teacher" && <div className="mb-4"><Button variant="outline" onClick={() => setGroup(true)}><UsersRound />Write to a class</Button></div>}
    <Load<Contact[]> path="/chat">{(people) => {
      const person = people.find((p) => p.id === open);
      if (!people.length) return <Empty icon={MessagesSquare}>{user.role === "teacher" ? "No students or parents in your classes have an account yet." : "Your class has no teachers with an account yet."}</Empty>;
      return <div className="soft grid overflow-hidden rounded-2xl border bg-card md:grid-cols-[20rem_1fr]">
        <div className={cn("border-r", person && "max-md:hidden")}><div className="border-b p-3"><Input type="search" aria-label="Find a person" placeholder="Find a person" value={q} onChange={(e) => setQ(e.target.value)} /></div>
          <ul className="max-h-[min(62dvh,38rem)] divide-y overflow-y-auto">{people.filter((p) => `${p.name} ${p.about}`.toLowerCase().includes(q.toLowerCase())).map((p) => (
            <li key={p.id}><button type="button" aria-current={p.id === open || undefined} onClick={() => setOpen(p.id)} className={cn("flex w-full items-center gap-3 px-4 py-3 text-left hover:bg-accent focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none focus-visible:ring-inset", p.id === open && "bg-secondary")}><Avatar name={p.name} photo={p.photo} />
              <span className="min-w-0 flex-1"><span className="block truncate font-medium" translate="no">{p.name}</span><span className="block truncate text-sm text-muted-foreground" translate="no">{p.last ?? p.about}</span></span>
              {p.unread > 0 && <b className="grid h-5 min-w-5 place-items-center rounded-full bg-primary px-1.5 text-xs text-white">{p.unread}</b>}</button></li>))}</ul></div>
        <div className={cn(!person && "max-md:hidden")}>{person ? <Conversation key={person.id} person={person} back={() => setOpen(null)} /> : <div className="grid h-full min-h-72 place-items-center p-6 text-muted-foreground">Choose a person to read and write messages.</div>}</div></div>; }}</Load>
    {group && <Modal heading="Write to a class" about="Each person gets their own private message." onClose={() => setGroup(false)}><SmartForm submit="Send message" fields={[
      { name: "section_id", label: "Section", type: "ref", ref: "sections", required: true }, { name: "to", label: "To", type: "choice", choices: ["both", "parents", "students"], names: { both: "Parents and students" }, required: true, default: "both" }, { name: "body", label: "Message", type: "text", required: true }]}
      onSubmit={async ({ section_id, ...v }) => { if (await run(() => api.post(`/chat/class/${section_id}`, v), (r) => `Sent to ${r.people} people`)) setGroup(false); }} /></Modal>}</>;
}

// --- Parent-teacher meetings ---
function BookMeeting() {
  const run = useRun();
  const [slot, setSlot] = useState<Row | null>(null);
  return <Load<{ items: Row[] }> path="/r/meeting_slots?size=200&sort=date">{({ items }) => {
    const booked = items.filter((s) => s.student_id), free = items.filter((s) => !s.student_id);
    const when = (s: Row) => <>{showDate(s.date)}, {hm(s.start_time)}–{hm(s.end_time)}{s.place && <span translate="no">, {s.place}</span>}</>;
    return <Grid><Panel heading="Free times">{free.length ? <Rows>{free.map((s) => <Line key={s.id} icon={CalendarClock} main={<span translate="no">{s._labels?.staff_id}</span>} sub={when(s)}><Button size="sm" onClick={() => setSlot(s)}>Book meeting</Button></Line>)}</Rows> : <None>No free times right now. You'll see them here when a teacher offers some.</None>}</Panel>
      <Panel heading="Your meetings">{booked.length ? <Rows>{booked.map((s) => <Line key={s.id} icon={CalendarCheck} main={<span translate="no">{s._labels?.staff_id}</span>} sub={<>{when(s)}<span className="block" translate="no">{[s._labels?.student_id, s.topic].filter(Boolean).join(": ")}</span></>}><Act size="sm" variant="outline" onClick={() => run(() => api.post(`/meetings/${s.id}/cancel`), "Meeting cancelled")}>Cancel</Act></Line>)}</Rows> : <None>You have no meetings booked.</None>}</Panel>
      {slot && <Modal heading="Book this meeting" onClose={() => setSlot(null)}><p>{when(slot)}</p><SmartForm submit="Book meeting" fields={[CHILD, { name: "topic", label: "What would you like to talk about?", type: "text" }]}
        onSubmit={async (v) => { if (await run(() => api.post(`/meetings/${slot.id}/book`, v), "Meeting booked")) setSlot(null); }} /></Modal>}</Grid>; }}</Load>;
}
function OfferTimes() {
  const run = useRun(), { user } = useMeta();
  const [n, setN] = useState(0);
  return <Panel className="max-w-2xl" heading="Offer meeting times"><Hint>The time is split into equal meetings. Parents of the students you teach can book one.</Hint>
    <SmartForm key={n} submit="Offer times" steps={[{ name: "", fields: [
      { name: "date", label: "Date", type: "date", required: true }, { name: "minutes", label: "Minutes for each meeting", type: "int", required: true, default: 15 }, { name: "start_time", label: "From", type: "time", required: true }, { name: "end_time", label: "To", type: "time", required: true },
      { name: "place", label: "Place", type: "string" }, ...(user.role === "teacher" ? [] : [{ name: "staff_id", label: "Staff member", type: "ref", ref: "staff", help: "Leave empty for yourself" } as FormField])] }]}
      onSubmit={async (v) => { if (await run(() => api.post("/meetings/open", v), (r) => `${r.created} meeting times added`)) setN(n + 1); }} /></Panel>;
}

// --- Consent forms ---
type Form = { id: number; title: string; details: string; due_on: string; open: boolean; student_id: number; student: string; answer: string | null; signed_name: string | null };
function SignForms() {
  const run = useRun(), { user } = useMeta();
  const [form, setForm] = useState<Form | null>(null);
  return <Load<Form[]> path="/consent">{(forms) => !forms.length ? <Empty icon={FileText}>There are no forms to sign.</Empty> : <div className="grid gap-4 lg:grid-cols-2">{forms.map((f) => (
    <Panel key={`${f.id}-${f.student_id}`} heading={<span translate="no">{f.title}</span>} action={f.answer ? <Status value={f.answer === "agreed" ? "approved" : "rejected"}>{title(f.answer)}</Status> : <Status value={f.open ? "pending" : "overdue"}>{f.open ? "Not answered" : "Closed"}</Status>}>
      <p className="text-sm text-muted-foreground"><span translate="no">{f.student}</span>, answer by {showDate(f.due_on)}</p><p className="my-3 whitespace-pre-wrap" translate="no">{f.details}</p>
      {f.open && <Button variant={f.answer ? "outline" : "default"} onClick={() => setForm(f)}>{f.answer ? "Change answer" : "Answer"}</Button>}</Panel>))}
    {form && <Modal heading={form.title} about="Typing your name counts as your signature." onClose={() => setForm(null)}><SmartForm submit="Sign and send" fields={[
      { name: "answer", label: "Your answer", type: "choice", choices: ["agreed", "declined"], names: { agreed: t("I agree"), declined: t("I don't agree") }, required: true, default: form.answer }, { name: "signed_name", label: "Your full name", type: "string", required: true, default: form.signed_name ?? user.name }]}
      onSubmit={async (v) => { if (await run(() => api.post(`/consent/${form.id}/reply`, { ...v, student_id: form.student_id }), "Answer saved")) setForm(null); }} /></Modal>}</div>}</Load>;
}
export function FormReplies({ id }: { id: number }) {
  return <Load<Row[]> path={`/consent/${id}/replies`}>{(rows) => { const count = (a: string | null) => rows.filter((r) => r.answer === a).length;
    return <><div className="mb-4 flex flex-wrap gap-2"><Status value="approved">{`${count("agreed")} agreed`}</Status><Status value="rejected">{`${count("declined")} declined`}</Status><Status value="pending">{`${count(null)} not answered`}</Status></div>
      <Records rows={rows} keyOf={(r) => r.id} columns={[{ label: "Student", cell: (r) => <Name>{r.name}</Name> }, { label: "Answer", cell: (r) => r.answer ? <Status value={r.answer === "agreed" ? "approved" : "rejected"}>{title(r.answer)}</Status> : <Status value="pending">Not answered</Status> }, { label: "Signed by", cell: (r) => <span translate="no">{r.signed_name ?? "–"}</span> }]} /></>; }}</Load>;
}

// --- Quizzes ---
type Q = { id: number; question: string; kind: string; marks: number; topic: string | null; difficulty: string; options: Record<string, string>; answer?: string | null; chosen?: string | null };
type Attempt = { id: number; title: string; seconds_left: number; answers: Record<string, string>; questions: Q[] };
const QUIZ: Record<string, [string, string]> = { open: ["pending", "Open"], started: ["pending", "Started"], soon: ["draft", "Not open yet"], missed: ["overdue", "Missed"], done: ["approved", "Done"] };

function TakeQuiz({ quiz, done }: { quiz: Attempt; done: () => void }) {
  const run = useRun();
  const [answers, setAnswers] = useState(quiz.answers);
  const [end] = useState(() => Date.now() + quiz.seconds_left * 1000);
  const [left, setLeft] = useState(quiz.seconds_left);
  const [saved, setSaved] = useState(true);
  const now = useRef(answers), over = useRef(false), queue = useRef<Promise<unknown>>(Promise.resolve());
  const finish = async () => {
    if (over.current) return;
    over.current = true;
    await queue.current;
    if (await run(() => api.put(`/quizzes/${quiz.id}/answers`, { answers: now.current, finish: true }), "Quiz handed in")) done(); else over.current = false;
  };
  useEffect(() => { const timer = setInterval(() => { const s = Math.max(0, Math.ceil((end - Date.now()) / 1000)); setLeft(s); if (!s) { clearInterval(timer); void finish(); } }, 500); return () => clearInterval(timer); }, []);
  // Each choice is saved in turn, so closing the page doesn't lose work.
  const choose = (id: number, key: string) => {
    const next = { ...now.current, [id]: key };
    now.current = next; setAnswers(next);
    queue.current = queue.current.then(() => over.current ? null : api.put(`/quizzes/${quiz.id}/answers`, { answers: now.current }).then(() => setSaved(true), () => setSaved(false)));
  };
  const count = Object.keys(answers).length;
  return <div className="mx-auto max-w-3xl">
    <div className="sticky top-16 z-10 mb-5 flex flex-wrap items-center gap-3 rounded-2xl border bg-card p-4 shadow-sm"><h2 className="flex-1 font-semibold" translate="no">{quiz.title}</h2><span className="text-sm text-muted-foreground">{`${count} of ${quiz.questions.length} answered`}</span>
      <span role="timer" className={cn("flex items-center gap-2 font-semibold tabular-nums", left < 60 && "text-bad")}><Clock className="size-4" aria-hidden />{Math.floor(left / 60)}:{String(left % 60).padStart(2, "0")}</span></div>
    {!saved && <p role="alert" className="mb-4 rounded-xl bg-amber-500/15 p-3 text-sm text-warn">Your last answer hasn't been saved. Check your connection.</p>}
    <ol className="grid gap-4">{quiz.questions.map((q, i) => <li key={q.id}><fieldset className="soft rounded-2xl border bg-card p-5"><legend className="sr-only">{`Question ${i + 1}`}</legend>
      <p className="mb-3 font-medium"><span className="mr-2 text-muted-foreground">{i + 1}.</span><span className="whitespace-pre-wrap" translate="no">{q.question}</span></p>
      <div className="grid gap-2">{Object.entries(q.options).map(([k, v]) => <label key={k} className={cn("flex cursor-pointer items-center gap-3 rounded-xl border p-3 has-focus-visible:ring-3 has-focus-visible:ring-ring/50", answers[q.id] === k ? "border-primary bg-secondary" : "hover:bg-muted")}>
        <input type="radio" name={`q${q.id}`} className="accent-primary" checked={answers[q.id] === k} onChange={() => choose(q.id, k)} /><span translate="no">{v}</span></label>)}</div></fieldset></li>)}</ol>
    <div className="mt-5 flex justify-end"><Act onClick={finish}>Hand in quiz</Act></div></div>;
}
type Outcome = { title: string; score: number; out_of: number; closes_at: string; closed: boolean; questions: Q[] };
const QuizResult = ({ id }: { id: number }) => <Load<Outcome> path={`/quizzes/${id}/result`}>{(r) => <div className="grid gap-4"><p className="text-3xl font-semibold tabular-nums">{r.score} / {r.out_of}</p>
  {!r.closed && <Hint>{`The right answers appear after the quiz closes on ${showTime(r.closes_at)}.`}</Hint>}
  {r.questions.map((q, i) => <div key={q.id} className="rounded-xl border p-4"><p className="mb-2 font-medium" translate="no">{i + 1}. {q.question}</p><ul className="grid gap-1 text-sm">{Object.entries(q.options).map(([k, v]) => (
    <li key={k} className={cn("flex items-center gap-2", k === q.answer ? "font-semibold text-good" : k === q.chosen ? "text-bad" : "text-muted-foreground")}><span translate="no">{v}</span>{k === q.answer && <span>(right answer)</span>}{k === q.chosen && k !== q.answer && <span>(your answer)</span>}</li>))}</ul></div>)}</div>}</Load>;
function MyQuizzes() {
  const run = useRun();
  const [taking, setTaking] = useState<Attempt | null>(null);
  const [result, setResult] = useState<Row | null>(null);
  if (taking) return <TakeQuiz quiz={taking} done={() => { setResult({ id: taking.id, title: taking.title }); setTaking(null); }} />;
  return <><Load<Row[]> path="/my-quizzes">{(rows) => !rows.length ? <Empty icon={ListChecks}>No quizzes yet.</Empty> : <Panel><Rows>{rows.map((q) => (
    <Line key={q.id} icon={ListChecks} main={<span translate="no">{q.title}</span>} sub={<><span translate="no">{q._labels?.subject_id}</span>{`, ${q.minutes} minutes`}<span className="block">{q.state === "soon" ? `Opens ${showTime(q.opens_at)}` : `Closes ${showTime(q.closes_at)}`}</span></>}>
      {q.state === "done" ? <Button size="sm" variant="outline" onClick={() => setResult(q)}>{q.score} / {q.out_of}</Button> : <Status value={QUIZ[q.state][0]}>{QUIZ[q.state][1]}</Status>}
      {(q.state === "open" || q.state === "started") && <Act size="sm" onClick={async () => { let a: Attempt | null = null; await run(async () => { a = await api.post<Attempt>(`/quizzes/${q.id}/start`); }); setTaking(a); }}>{q.state === "open" ? "Start" : "Carry on"}</Act>}</Line>))}</Rows></Panel>}</Load>
    {result && <Modal heading={result.title} onClose={() => setResult(null)}><QuizResult id={result.id} /></Modal>}</>;
}

/** Choose questions from the bank for a quiz or a printed paper. */
export function ChooseQuestions({ kind, id, done }: { kind: "quizzes" | "papers"; id: number; done: () => void }) {
  return <Load<{ sheet: Row; chosen: Q[]; bank: Q[] }> path={`/${kind}/${id}/questions`}>{(d) => <Chooser key={d.chosen.map((q) => q.id).join()} kind={kind} d={d} done={done} />}</Load>;
}
function Chooser({ kind, d, done }: { kind: "quizzes" | "papers"; d: { sheet: Row; chosen: Q[]; bank: Q[] }; done: () => void }) {
  const run = useRun(), go = useNavigate();
  const [ids, setIds] = useState(d.chosen.map((q) => q.id));
  const [q, setQ] = useState("");
  const all = [...d.chosen, ...d.bank.filter((b) => !d.chosen.some((c) => c.id === b.id))];
  const marks = all.filter((x) => ids.includes(x.id)).reduce((n, x) => n + x.marks, 0);
  const open = kind === "papers" || d.sheet.status === "draft";
  const save = () => run(() => api.put(`/${kind}/${d.sheet.id}/questions`, { ids }), "Questions saved");
  if (!all.length) return <Empty icon={ListChecks}>There are no questions for this subject yet. Add some under Quizzes and question bank.</Empty>;
  return <div className="grid gap-4"><div className="flex flex-wrap items-center gap-3"><Input type="search" className="sm:w-64" aria-label="Find a question" placeholder="Find a question" value={q} onChange={(e) => setQ(e.target.value)} />
    <span className="text-sm text-muted-foreground">{`${ids.length} chosen, ${marks} marks`}{kind === "papers" && <span className={cn(marks !== d.sheet.max_marks && "text-warn")}>{` (paper has ${d.sheet.max_marks})`}</span>}</span></div>
    <ul className="grid max-h-[50dvh] gap-1 overflow-y-auto">{all.filter((x) => `${x.question} ${x.topic ?? ""}`.toLowerCase().includes(q.toLowerCase())).map((x) => <li key={x.id}><Label className="flex items-start gap-3 rounded-lg p-3 font-normal hover:bg-muted">
      <Checkbox disabled={!open} checked={ids.includes(x.id)} onCheckedChange={() => setIds(ids.includes(x.id) ? ids.filter((i) => i !== x.id) : [...ids, x.id])} /><span className="min-w-0 flex-1"><span className="block break-words" translate="no">{x.question}</span><span className="text-xs text-muted-foreground">{title(x.difficulty)}, {`${x.marks} marks`}{x.topic && <span translate="no">, {x.topic}</span>}</span></span></Label></li>)}</ul>
    {open && <footer className="flex flex-wrap justify-end gap-2">{kind === "papers" && <Act variant="outline" onClick={async () => { if (await save()) go(`/question-paper/${d.sheet.id}`); }}><Printer />Save and print</Act>}<Act onClick={async () => { if (await save()) done(); }}>Save questions</Act></footer>}</div>;
}
export const QuizScores = ({ id }: { id: number }) => <Load<Row[]> path={`/quizzes/${id}/results`}>{(rows) => <Records rows={rows} keyOf={(r) => r.id} columns={[{ label: "Student", cell: (r) => <Name>{r.name}</Name> }, { label: "Number", cell: (r) => r.number },
  { label: "Status", cell: (r) => <Status value={r.state === "done" ? "approved" : "pending"}>{r.state === "done" ? "Done" : r.state === "started" ? "Started" : "Not taken"}</Status> }, { label: "Marks", num: true, cell: (r) => r.score === null ? "–" : `${r.score} / ${r.out_of}` }]} />}</Load>;

export function QuestionPaper() {
  const { id } = useParams(), { school } = useMeta(), go = useNavigate();
  return <><div className="no-print mb-5 flex justify-between"><Button variant="outline" onClick={() => go(-1)}><ArrowLeft />Back</Button><Button onClick={() => print()}><Printer />Print or save as PDF</Button></div>
    <Load<{ sheet: Row; chosen: Q[] }> path={`/papers/${id}/questions`}>{({ sheet, chosen }) => <article className="soft mx-auto max-w-3xl rounded-2xl border border-slate-200 bg-white p-6 text-slate-900 sm:p-10 print:border-0 print:p-0 print:shadow-none">
      <header className="mb-6 border-b-2 border-slate-900 pb-4 text-center"><p className="text-xl font-bold" translate="no">{school?.name}</p><h1 className="mt-1 text-lg font-semibold" translate="no">{sheet.title}</h1><p className="mt-2 flex justify-between text-sm"><span>Date: {showDate(sheet.date)}</span><span>Maximum marks: {sheet.max_marks}</span></p></header>
      {!chosen.length ? <None>No questions have been chosen for this paper.</None> : <ol className="grid gap-6">{chosen.map((q, i) => <li key={q.id} className="break-inside-avoid"><div className="flex justify-between gap-4"><p className="whitespace-pre-wrap"><b className="mr-2">{i + 1}.</b><span translate="no">{q.question}</span></p><span className="shrink-0">[{q.marks}]</span></div>
        {q.kind === "written" ? <div className="h-24" /> : <ol className="mt-2 ml-6 grid gap-1 sm:grid-cols-2">{Object.entries(q.options).map(([k, v]) => <li key={k} translate="no">({k}) {v}</li>)}</ol>}</li>)}</ol>}</article>}</Load></>;
}

// --- Teaching ---
function NeedsHelp() {
  return <Load<Row[]> path="/support">{(rows) => <><Hint>Attendance below 75% over 60 days, or average published marks below 40%.</Hint>{!rows.length ? <Empty icon={ShieldCheck}>No students are below these levels.</Empty> : <Records rows={rows} keyOf={(r) => r.id} columns={[
    { label: "Student", cell: (r) => <Name>{r.name}</Name> }, { label: "Section", cell: (r) => <span translate="no">{r.section ?? "–"}</span> }, { label: "Attendance", num: true, cell: (r) => <span className={cn(r.low_attendance && "font-semibold text-bad")}>{r.attendance === null ? "–" : `${r.attendance}%`}</span> }, { label: "Marks", num: true, cell: (r) => <span className={cn(r.low_marks && "font-semibold text-bad")}>{r.marks === null ? "–" : `${r.marks}%`}</span> },
    { label: "Actions", actions: true, cell: (r) => <Button size="sm" variant="outline" asChild><Link to={`/progress/${r.id}`}>Progress</Link></Button> }]} />}</>}</Load>;
}
function Syllabus() {
  return <Load<Row[]> path="/syllabus">{(rows) => !rows.length ? <Empty icon={BookOpen}>Add lesson plans to follow progress here.</Empty> : <Records rows={rows} keyOf={(r) => `${r.section}-${r.subject}`} columns={[{ label: "Section", cell: (r) => <Name>{r.section}</Name> }, { label: "Subject", cell: (r) => <span translate="no">{r.subject}</span> },
    { label: "Completed", cell: (r) => { const p = Math.round((100 * r.completed) / r.planned); return <span className="flex items-center gap-3 max-md:justify-end"><span className="h-2 w-28 overflow-hidden rounded-full bg-muted" aria-hidden><i className="block h-full bg-primary" style={{ width: `${p}%` }} /></span><span className="tabular-nums">{p}%</span></span>; } },
    { label: "Lessons", num: true, cell: (r) => `${r.completed} / ${r.planned}` }, { label: "Behind", num: true, cell: (r) => r.behind ? <span className="font-semibold text-bad">{r.behind}</span> : 0 }]} />}</Load>;
}
function CoverLessons() {
  const { today } = useMeta(), run = useRun();
  const [day, setDay] = useState(today);
  return <><div className="mb-5 grid gap-1.5 sm:w-64"><Label>Date</Label><DatePicker label="Date" value={day} onChange={(d) => d && setDay(d)} /></div><Hint>Lessons whose teacher is on approved leave or marked away. Only teachers who are free at that time are listed.</Hint>
    <Load<Row[]> key={day} path={`/cover${query({ day })}`}>{(rows) => !rows.length ? <Empty icon={CalendarCheck}>No lessons need cover on this day.</Empty> : <Records rows={rows} keyOf={(r) => r.id} columns={[
      { label: "Lesson", cell: (r) => <Name>{r._labels?.section_id}, {r._labels?.subject_id}</Name> }, { label: "Time", cell: (r) => `${hm(r.start_time)}–${hm(r.end_time)}` }, { label: "Away", cell: (r) => <span translate="no">{r._labels?.staff_id ?? "–"}</span> },
      { label: "Covered by", cell: (r) => { const list: { id: number; name: string }[] = r.cover_id && !r.free.some((f: any) => f.id === r.cover_id) ? [{ id: r.cover_id, name: r.cover }, ...r.free] : r.free;
        return day < today ? <span translate="no">{r.cover ?? "–"}</span> : list.length ? <Choice className="min-w-44" label="Covered by" empty="Nobody yet" value={String(r.cover_id ?? "")} options={list.map((f) => String(f.id))} names={Object.fromEntries(list.map((f) => [f.id, f.name]))} onChange={(v) => run(() => api.put("/cover", { slot_id: r.id, date: day, staff_id: v ? Number(v) : null }), v ? "Teacher told about this lesson" : "Cover removed")} /> : "Nobody is free"; } }]} />}</Load></>;
}

// --- Student planner ---
type Plan = { kind: string; id: number; title: string; date: string; sub: string | null; done: boolean; remind: boolean; module: string };
const PLAN: Record<string, [LucideIcon, string]> = { homework: [ClipboardList, "Homework"], exam: [FileText, "Exam"], quiz: [ListChecks, "Quiz"], task: [Check, "My task"] };
function Planner() {
  const run = useRun(), { today } = useMeta();
  return <Load<Plan[]> path="/planner">{(items) => !items.length ? <Empty icon={CalendarDays}>Nothing is planned. Add your own tasks under Tasks.</Empty> : <div className="grid max-w-3xl gap-4">{[...new Set(items.map((i) => i.date))].map((d) => (
    <Panel key={d} heading={<span className={cn(d < today && "text-bad")}>{d === today ? "Today" : showDate(d)}</span>}><Rows>{items.filter((i) => i.date === d).map((i) => <Line key={`${i.kind}${i.id}`} icon={PLAN[i.kind][0]} main={<span className={cn(i.done && "line-through opacity-60")} translate="no">{i.title}</span>} sub={<>{PLAN[i.kind][1]}{i.sub && <span translate="no">, {i.sub}</span>}</>}>
      {i.remind && <Status value="pending">Reminder</Status>}{i.kind === "task" ? <Checkbox aria-label={`Done: ${i.title}`} checked={i.done} onCheckedChange={(v) => run(() => api.patch(`/r/study_tasks/${i.id}`, { done: !!v }))} /> : i.done ? <Status value="approved">Done</Status> : <Button size="sm" variant="outline" asChild><Link to={`/m/${i.module}`}>Open</Link></Button>}</Line>)}</Rows></Panel>))}</div>}</Load>;
}

// --- Clubs, events, badges ---
function Activities() {
  const run = useRun();
  const card = (kind: "clubs" | "events", x: Row, name: string, sub: ReactNode) => <Panel key={x.id} heading={<span translate="no">{name}</span>} action={x.joined && <Status value="approved">Joined</Status>}>
    <div className="text-sm text-muted-foreground">{sub}</div><p className="my-3 whitespace-pre-wrap" translate="no">{x.about ?? x.description}</p>
    <div className="flex items-center justify-between gap-3"><span className="text-sm text-muted-foreground">{x.left === null ? `${x.members} joined` : `${x.left} places left`}</span>
      {x.joined ? <Act size="sm" variant="outline" onClick={() => run(() => api.post(`/activities/${kind}/${x.id}/leave`), "You have left")}>{kind === "clubs" ? "Leave club" : "Cancel sign-up"}</Act> : kind === "clubs" && !x.is_open ? <Status value="draft">Closed</Status> : <Act size="sm" disabled={x.left === 0} onClick={() => run(() => api.post(`/activities/${kind}/${x.id}/join`), "You have joined")}>{x.left === 0 ? "Full" : "Join"}</Act>}</div></Panel>;
  return <Load<{ clubs: Row[]; events: Row[] }> path="/activities">{(d) => <div className="grid gap-6">
    <section><h2 className="mb-3 text-lg font-semibold">Clubs</h2>{d.clubs.length ? <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">{d.clubs.map((c) => card("clubs", c, c.name, <span translate="no">{[c.meets, c._labels?.staff_id].filter(Boolean).join(", ")}</span>))}</div> : <Empty icon={UsersRound}>No clubs yet.</Empty>}</section>
    <section><h2 className="mb-3 text-lg font-semibold">Events</h2>{d.events.length ? <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">{d.events.map((e) => card("events", e, e.title, <>{showTime(e.starts_at)}{e.location && <span translate="no">, {e.location}</span>}</>))}</div> : <Empty icon={PartyPopper}>No events are open for sign-up.</Empty>}</section></div>}</Load>;
}
type Badge = { title: string; kind: string; about: string | null; on: string | null };
function Badges() {
  return <Load<{ children: { id: number; student: { name: string } }[] }> path="/portal">{({ children }) => !children.length ? <Empty icon={Award}>No student record is linked to this account yet.</Empty> : <div className="grid gap-6">{children.map((c) => (
    <section key={c.id}>{children.length > 1 && <h2 className="mb-3 text-lg font-semibold" translate="no">{c.student.name}</h2>}<Load<Badge[]> path={`/badges/${c.id}`}>{(items) => !items.length ? <Empty icon={Award}>No badges yet. They come from good attendance, homework, marks and clubs.</Empty> : <ul className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">{items.map((b, i) => (
      <li key={i} className="soft flex items-center gap-4 rounded-2xl border bg-card p-4"><span className="grid size-12 shrink-0 place-items-center rounded-full bg-amber-500/15 text-warn"><Award className="size-6" aria-hidden /></span><span className="min-w-0"><b className="block font-semibold">{b.title}</b><span className="block text-sm text-muted-foreground">{b.about ?? title(b.kind)}</span>{b.on && <span className="text-xs text-muted-foreground">{showDate(b.on)}</span>}</span></li>))}</ul>}</Load></section>))}</div>}</Load>;
}

// --- Progress across exams ---
type Card = { student: { id: number; name: string; section: string | null }; exams: { id: number; name: string; percent: number; subjects: { subject: string; marks: number | null; max: number }[] }[] };
export function Progress() {
  const { id } = useParams(), go = useNavigate();
  const [subject, setSubject] = useState("");
  return <><Button variant="outline" className="mb-5" onClick={() => go(-1)}><ArrowLeft />Back</Button><Load<Card> path={`/report-card/${id}`}>{(d) => {
    const exams = [...d.exams].reverse(), names = [...new Set(exams.flatMap((e) => e.subjects.map((s) => s.subject)))].sort();
    const mark = (e: Card["exams"][0], s: string) => { const x = e.subjects.find((y) => y.subject === s); return !x || x.marks === null ? null : Math.round((100 * x.marks) / x.max); };
    const rows = names.map((s) => { const seen = exams.map((e) => mark(e, s)).filter((v) => v !== null); return { s, first: seen[0] ?? null, last: seen.at(-1) ?? null, change: seen.length > 1 ? seen.at(-1)! - seen[0] : null }; });
    const points = exams.map((e) => ({ exam: e.name, percent: subject ? mark(e, subject) : Math.round(e.percent) })).filter((p): p is { exam: string; percent: number } => p.percent !== null);
    return <div className="grid gap-5"><header><h1 className="text-xl font-semibold sm:text-2xl" translate="no">{d.student.name}</h1><p className="text-sm text-muted-foreground" translate="no">{d.student.section}</p></header>
      {!exams.length ? <Empty icon={TrendingUp}>Progress appears here after the first results are published.</Empty> : <>
        <Trend heading="Marks across exams" about={subject ? undefined : "All subjects together"} x="exam" dataKey="percent" name="Marks" domain={[0, 100]} format={(v) => `${v}%`} data={points} tools={<Choice className="w-44" label="Subject" empty="All subjects" value={subject} options={names} names={Object.fromEntries(names.map((n) => [n, n]))} onChange={setSubject} />} />
        <Records rows={rows} keyOf={(r) => r.s} columns={[{ label: "Subject", cell: (r) => <Name>{r.s}</Name> }, { label: "First exam", num: true, cell: (r) => r.first === null ? "–" : `${r.first}%` }, { label: "Latest exam", num: true, cell: (r) => r.last === null ? "–" : `${r.last}%` },
          { label: "Change", num: true, cell: (r) => r.change === null ? "–" : <span className={cn("inline-flex items-center gap-1", r.change > 0 ? "text-good" : r.change < 0 && "text-bad")}>{r.change > 0 ? <TrendingUp className="size-4" aria-hidden /> : r.change < 0 && <TrendingDown className="size-4" aria-hidden />}{r.change > 0 && "+"}{r.change}</span> }]} /></>}</div>; }}</Load></>;
}

// --- Digital ID ---
function DigitalId() {
  const { school } = useMeta();
  return <Load<Row> path="/id-card">{(c) => <article className="soft mx-auto max-w-sm overflow-hidden rounded-3xl border bg-white text-slate-900"><header className="flex items-center gap-3 bg-[#0c1b36] p-5 text-white">{school?.logo_url && <img src={school.logo_url} alt="" className="size-10 rounded-lg bg-white object-contain" />}<div><p className="font-semibold" translate="no">{school?.name}</p><p className="text-sm text-slate-200">Student ID</p></div></header>
    <div className="grid justify-items-center gap-1 p-6 text-center">{c.photo ? <img src={c.photo} alt="" className="size-24 rounded-full object-cover" /> : <span className="grid size-24 place-items-center rounded-full bg-slate-100 text-slate-500"><IdCard className="size-10" aria-hidden /></span>}
      <h2 className="mt-3 text-xl font-bold" translate="no">{c.name}</h2><p className="text-slate-600" translate="no">{[c.section, c.number].filter(Boolean).join(", ")}</p>
      <p className="text-sm text-slate-600">{c.date_of_birth && <>Born {showDate(c.date_of_birth)}</>}{c.blood_group && <span className="ml-3">Blood group {c.blood_group}</span>}</p>
      <img src={c.qr} alt="QR code that staff can scan" className="mt-4 size-44" /><p className="text-xs text-slate-500">Staff scan this code and sign in to confirm the card.</p></div></article>}</Load>;
}
export function CheckId() {
  const { code } = useParams();
  return <div className="mx-auto max-w-lg"><h1 className="mb-5 text-2xl font-semibold">Student ID check</h1><Load<Row> path={`/id-card/${code}`}>{(s) => <Panel><div className="mb-4 flex items-center gap-4"><Avatar name={s.name} photo={s.photo} className="size-16 text-lg" /><h2 className="flex-1 text-xl font-semibold" translate="no">{s.name}</h2><Status value={s.status} /></div>
    <Facts items={[["Admission number", s.number], ["Section", s.section ?? "–"]]} /></Panel>}</Load></div>;
}

/** Lists a family doesn't see as tables, because a screen here replaces them. */
export const FAMILY_HIDES = new Set(["meeting_slots", "consent_forms", "consent_replies", "quizzes", "clubs", "club_members", "event_signups", "achievements"]);
export type PanelInfo = { name: string; view: ComponentType; needs?: string; roles?: string[]; not?: string[]; first?: boolean };
export const CLASSROOM: Record<string, PanelInfo[]> = {
  messages: [{ name: "Chats", view: ChatPage, first: true }],
  meetings: [{ name: "Book a meeting", view: BookMeeting, roles: ["parent"], first: true }, { name: "Offer times", view: OfferTimes, needs: "create", not: ["parent", "student"] }],
  consent: [{ name: "Forms to sign", view: SignForms, roles: ["parent"], first: true }],
  quizzes: [{ name: "My quizzes", view: MyQuizzes, roles: ["student"], first: true }],
  lesson_plans: [{ name: "Syllabus progress", view: Syllabus }],
  planner: [{ name: "Planner", view: Planner, first: true }],
  activities: [{ name: "Join in", view: Activities, roles: ["student"], first: true }],
  behavior: [{ name: "Badges", view: Badges, roles: ["parent", "student"], first: true }],
  certificates: [{ name: "Digital ID", view: DigitalId, roles: ["student"], first: true }],
};
export { CoverLessons, NeedsHelp };
export const useTodo = () => { const { user } = useMeta(); return useQuery({ queryKey: ["/todo"], queryFn: () => api.get<Todo[]>("/todo"), enabled: TODO_ROLES.includes(user.role) }).data ?? []; };
