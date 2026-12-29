/** Changing your own details. */
import { useState } from "react";
import { api } from "@/api";
import { PasswordInput } from "@/app/form";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { useRun } from "@/lib/core";

export function EditProfile({ account, onDone }: { account: any; onDone: () => void }) {
  const run = useRun();
  const [v, setV] = useState({ full_name: account.full_name, username: account.username, email: account.email ?? "", phone: account.phone ?? "", current_password: "" });
  const secure = v.username.trim().toLowerCase() !== account.username || v.email.trim().toLowerCase() !== (account.email ?? "");
  const [busy, setBusy] = useState(false);
  const set = (name: keyof typeof v) => (e: { target: { value: string } }) => setV({ ...v, [name]: e.target.value });
  return <form className="grid gap-4" onSubmit={async (e) => {
    e.preventDefault(); setBusy(true);
    const ok = await run(() => api.put("/auth/profile", { full_name: v.full_name.trim(), username: v.username.trim(), email: v.email.trim() || null, phone: v.phone.trim() || null, current_password: secure ? v.current_password : null }), "Profile saved");
    setBusy(false); if (ok) onDone();
  }}>
    <div className="grid gap-1.5"><Label htmlFor="p-name">Full name</Label><Input id="p-name" required minLength={2} maxLength={120} autoComplete="name" value={v.full_name} onChange={set("full_name")} /></div>
    <div className="grid gap-1.5"><Label htmlFor="p-user">Username</Label><Input id="p-user" required minLength={3} maxLength={60} autoComplete="username" value={v.username} onChange={set("username")} /><p className="text-xs text-muted-foreground">You sign in with this. Letters, numbers, dots, dashes and @</p></div>
    <div className="grid gap-4 sm:grid-cols-2"><div className="grid content-start gap-1.5"><Label htmlFor="p-email">Email</Label><Input id="p-email" type="email" maxLength={200} autoComplete="email" value={v.email} onChange={set("email")} /></div>
      <div className="grid gap-1.5"><Label htmlFor="p-phone">Phone</Label><Input id="p-phone" type="tel" maxLength={20} autoComplete="tel" value={v.phone} onChange={set("phone")} /><p className="text-xs text-muted-foreground">With country code, for example +919876543210</p></div></div>
    {secure && <div className="grid gap-1.5"><Label htmlFor="p-pass">Current password</Label><PasswordInput id="p-pass" required autoComplete="current-password" value={v.current_password} onChange={set("current_password")} /><p className="text-xs text-muted-foreground">Needed to change your username or email</p></div>}
    <footer className="flex justify-end gap-2"><Button type="button" variant="outline" onClick={onDone}>Cancel</Button><Button disabled={busy}>Save profile</Button></footer></form>;
}
