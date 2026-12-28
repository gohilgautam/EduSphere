/**
 * Closing the last EduSphere tab signs the person out. A page can't tell a close from a refresh while it is leaving,
 * so this decides when the site is next opened, before anything is shown.
 */
import { schoolChoice } from "@/api";

const LOCK = "edusphere-tab", TAB = "tab", LEFT = "tab-left", SIGNED_IN = "signed-in";
/** A refresh is back within this time. A closed tab that is reopened later is not. */
const REFRESH_MS = 30_000;

export const rememberSignIn = () => localStorage.setItem(SIGNED_IN, "1");

/** Every open tab holds this lock, and the browser lets go of it when the tab closes or crashes. */
async function otherTabOpen() {
  if (!navigator.locks) return true;
  return !!(await navigator.locks.query()).held?.some((l) => l.name === LOCK);
}

function hold() {
  let release = () => {};
  const left = new Promise<void>((done) => { release = done; });
  void navigator.locks?.request(LOCK, { mode: "shared" }, () => left);
  return release;
}

export async function startTab() {
  const left = Number(sessionStorage.getItem(LEFT) ?? 0);
  const sameTab = sessionStorage.getItem(TAB) === "1" && (!left || Date.now() - left < REFRESH_MS);
  let ready = true;
  if (!sameTab && localStorage.getItem(SIGNED_IN) && !(await otherTabOpen())) {
    // Not api.post: a tab reopened in demo mode would answer this itself.
    const r = await fetch("/api/auth/logout", { method: "POST", credentials: "same-origin" }).catch(() => null);
    ready = !!r && (r.ok || r.status === 401);
    if (ready) { localStorage.removeItem(SIGNED_IN); schoolChoice.set(""); }
  }
  // When the server couldn't be reached, the next load tries again.
  if (ready) sessionStorage.setItem(TAB, "1"); else sessionStorage.removeItem(TAB);
  sessionStorage.removeItem(LEFT);
  // The browser may keep a page in memory for its Back button, so give up the lock on leaving and take it again on return.
  let release = hold();
  addEventListener("pagehide", () => { sessionStorage.setItem(LEFT, String(Date.now())); release(); });
  addEventListener("pageshow", (e) => { if (e.persisted) { sessionStorage.removeItem(LEFT); release = hold(); } });
}
