import { Laptop, Monitor, Moon, Pencil, Smartphone, Sun, UserRound } from "lucide-react";
import { useState } from "react";
import { useSearchParams } from "react-router-dom";
import { api } from "@/api";
import { SmartForm } from "@/app/form";
import { Act, Avatar, Facts, Grid, Hint, Line, Load, Modal, PageHeader, Panel, Rows, Status } from "@/app/kit";
import campus from "@/assets/photos/campus.jpg";
import { Button } from "@/components/ui/button";
import { Label } from "@/components/ui/label";
import { Switch } from "@/components/ui/switch";
import { Tabs, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { t } from "@/i18n";
import { showDate, showTime, title, useMeta, useRun } from "@/lib/core";
import { usePrefs, type Theme } from "@/lib/prefs";
import { cn } from "@/lib/utils";
import { EditPicture } from "./EditPicture";
import { EditProfile } from "./EditProfile";
import { PASSWORD } from "./fields";

const device = (ua: string) => {
  const browser = /Edg\//.test(ua) ? "Edge" : /Firefox\//.test(ua) ? "Firefox" : /Chrome\//.test(ua) ? "Chrome" : /Safari\//.test(ua) ? "Safari" : "Browser";
  const os = /Windows/.test(ua) ? "Windows" : /Android/.test(ua) ? "Android" : /iPhone|iPad/.test(ua) ? "iOS" : /Mac OS/.test(ua) ? "Mac" : /Linux/.test(ua) ? "Linux" : "unknown device";
  return `${browser} on ${os}`;
};

const THEMES: [Theme, string, typeof Sun][] = [["light", "Light", Sun], ["dark", "Dark", Moon], ["system", "Match device", Monitor]];

export default function Profile() {
  const run = useRun();
  const { user } = useMeta();
  const { theme, setTheme, calm, setCalm } = usePrefs();
  const [url, setUrl] = useSearchParams();
  const tab = url.get("tab") ?? "details";
  const [verify, setVerify] = useState<"email" | "sms" | null>(null);
  const [editing, setEditing] = useState(false);
  const [n, setN] = useState(0);
  const contact = (value: string | null, ok: boolean, channel: "email" | "sms", on: boolean) => !value ? <span className="text-muted-foreground">Not set</span> : <span className="flex flex-wrap items-center gap-2">{value}
    {ok ? <Status value="approved">Verified</Status> : on && <><Status value="pending">Not verified</Status><Act variant="link" className="h-auto p-0" onClick={async () => { if (await run(() => api.post("/auth/verify/send", { channel }), "Code sent")) setVerify(channel); }}>Verify</Act></>}</span>;
  return <>
    <PageHeader icon={UserRound} heading="My profile" about="Your details, sign-in and display settings." />
    <Tabs value={tab} onValueChange={(t) => setUrl({ tab: t }, { replace: true })} className="mb-5"><TabsList><TabsTrigger value="details">Details</TabsTrigger><TabsTrigger value="security">Security</TabsTrigger><TabsTrigger value="display">Display</TabsTrigger></TabsList></Tabs>
    <Load<any> path="/auth/account">{(a) => <>
      {tab === "details" && <Panel className="max-w-3xl overflow-hidden p-0"><img src={campus} alt="" className="h-28 w-full object-cover object-[50%_40%]" /><div className="px-6 pb-6"><div className="mb-5 flex flex-wrap items-end gap-4 pt-3">
        <Avatar name={a.full_name} photo={user.photo} className="relative -mt-12 size-20 border-4 border-card bg-card text-2xl" />
        <div className="flex-1"><h2 className="text-xl font-bold">{a.full_name}</h2><p className="text-muted-foreground">{[t(title(user.role)), a.school].filter(Boolean).join(", ")}</p></div><Button onClick={() => setEditing(true)}><Pencil />Edit profile</Button></div>
        <Facts items={[["Username", a.username], ["Email", contact(a.email, a.email_verified, "email", a.channels.email)], ["Phone", contact(a.phone, a.phone_verified, "sms", a.channels.sms)], ["Last sign-in", a.last_login_at ? showTime(a.last_login_at) : "–"], ["Account created", showDate(a.member_since)]]} />
        {!a.can_edit && <p className="mt-4 text-sm text-muted-foreground">You can change your picture. To change the other details, ask the school office.</p>}</div></Panel>}
      {tab === "security" && <Grid><Panel heading="Signed-in devices"><Rows>{a.sessions.map((s: any) => <Line key={s.id} icon={/Android|iPhone/.test(s.device) ? Smartphone : Laptop} main={device(s.device)} sub={`${s.ip}, last used ${showTime(s.last_seen_at)}`}>
        {s.current ? <Status value="active">This device</Status> : <Act size="sm" variant="outline" onClick={() => run(() => api.del(`/auth/sessions/${s.id}`), "Signed out on that device")}>Sign out</Act>}</Line>)}</Rows></Panel>
        <Panel heading="Change password"><SmartForm key={n} submit="Change password" fields={PASSWORD} onSubmit={async (v) => { if (await run(() => api.post("/auth/password", v), "Password changed")) setN(n + 1); }} /></Panel></Grid>}
      {tab === "display" && <Panel className="max-w-2xl" heading="Display"><Hint>These settings apply to this browser.</Hint>
        <div role="radiogroup" aria-label="Theme" className="grid grid-cols-3 gap-3">{THEMES.map(([id, name, Icon]) => <label key={id} className={cn("grid cursor-pointer justify-items-center gap-2 rounded-xl border p-4 text-center text-sm font-medium has-focus-visible:ring-3 has-focus-visible:ring-ring/50", theme === id ? "border-primary bg-accent" : "hover:bg-muted")}><input type="radio" className="sr-only" name="theme" checked={theme === id} onChange={() => setTheme(id)} /><Icon className="size-6" aria-hidden />{name}</label>)}</div>
        <Label className="mt-5 flex items-center justify-between gap-4 rounded-xl border p-4"><span>Reduce movement<span className="block text-sm font-normal text-muted-foreground">Stops page animations and keeps the 3D school still.</span></span><Switch checked={calm} onCheckedChange={setCalm} /></Label></Panel>}
      {editing && <Modal heading="Edit profile" onClose={() => setEditing(false)}><div className="grid gap-5"><EditPicture name={a.full_name} />{a.can_edit ? <EditProfile account={a} onDone={() => setEditing(false)} /> : <Button className="justify-self-end" onClick={() => setEditing(false)}>Done</Button>}</div></Modal>}
      {verify && <Modal heading="Enter your code" onClose={() => setVerify(null)}><SmartForm submit="Verify" fields={[{ name: "code", label: "6-digit code", type: "string", required: true }]} onSubmit={async (v) => { if (await run(() => api.post("/auth/verify/confirm", { ...v, channel: verify }), "Verified")) setVerify(null); }} /></Modal>}
    </>}</Load></>;
}
