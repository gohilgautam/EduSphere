export type Row = Record<string, any> & { id: number; _labels?: Record<string, string>; _photo?: string | null };
export type Field = {
  name: string; label: string; required: boolean; readonly: boolean;
  type: "string" | "text" | "int" | "decimal" | "bool" | "date" | "datetime" | "time" | "choice" | "ref" | "file" | "json";
  choices: string[] | null; ref: string | null; default: unknown; help: string | null;
};
export type List = {
  key: string; title: string; tab: boolean; write: string; search: boolean; approval: string | null; fields: Field[];
};
export type Module = {
  no: number; key: string; title: string; area: string; about: string; personal: boolean; actions: string[]; lists: List[];
};
export type Meta = {
  user: { id: number; name: string; username: string; role: string; photo?: string | null };
  school: { id: number; name: string; code: string; currency: string; timezone: string; logo_url?: string | null } | null;
  schools: { id: number; name: string }[];
  modules: Module[]; today: string; channels: Record<string, boolean>; online_payments: boolean; unread: number; unread_chats?: number;
};

export class ApiError extends Error {
  constructor(public status: number, message: string) { super(message); }
}

function explain(detail: unknown, status: number): string {
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail) && detail[0]) {
    const where = String(detail[0].loc?.at(-1) ?? "").replace(/_id$/, "").replace(/_/g, " ");
    return where && where !== "body" ? `${where[0].toUpperCase()}${where.slice(1)}: ${detail[0].msg}` : detail[0].msg;
  }
  return status >= 500 ? "The server had a problem. Try again in a moment." : "The request couldn't be completed.";
}

export const schoolChoice = {
  get: () => localStorage.getItem("school"),
  set: (id: string) => (id ? localStorage.setItem("school", id) : localStorage.removeItem("school")),
};

/** Demo mode answers requests from fictional records in the browser. It never contacts the server. */
export const demo = {
  role: () => sessionStorage.getItem("demo"),
  start: (role: string) => sessionStorage.setItem("demo", role),
  stop: () => sessionStorage.removeItem("demo"),
};

async function send(method: string, path: string, body?: unknown, school = schoolChoice.get()): Promise<Response> {
  const headers: Record<string, string> = {};
  if (school) headers["X-School-Id"] = school;
  if (body !== undefined && !(body instanceof FormData)) headers["Content-Type"] = "application/json";
  let r: Response;
  const as = demo.role();
  if (as) {
    const { demoServer } = await import("@/demo/server");
    r = await demoServer(as, method, path, body);
  } else try {
    r = await fetch(`/api${path}`, {
      method, headers, credentials: "same-origin",
      body: body === undefined ? undefined : body instanceof FormData ? body : JSON.stringify(body),
    });
  } catch {
    throw new ApiError(0, "Can't reach the server. Check your connection and try again.");
  }
  if (!r.ok) {
    const data = await r.json().catch(() => null);
    if (r.status === 401 && !path.startsWith("/auth/")) window.dispatchEvent(new Event("signed-out"));
    throw new ApiError(r.status, explain(data?.detail, r.status));
  }
  return r;
}

async function call<T = any>(method: string, path: string, body?: unknown, school?: string): Promise<T> {
  const r = await send(method, path, body, school);
  return r.status === 204 ? (undefined as T) : r.json();
}

/** `school` asks on behalf of one school instead of the one chosen at the top of the page. */
export const api = {
  get: <T = any>(path: string, school?: string) => call<T>("GET", path, undefined, school),
  post: <T = any>(path: string, body?: unknown, school?: string) => call<T>("POST", path, body, school),
  put: <T = any>(path: string, body: unknown) => call<T>("PUT", path, body),
  patch: <T = any>(path: string, body: unknown) => call<T>("PATCH", path, body),
  del: (path: string) => call<void>("DELETE", path),
  upload: <T = any>(path: string, file: File) => {
    const form = new FormData();
    form.append("file", file);
    return call<T>("POST", path, form);
  },
  /** Fetch a file and hand it to the browser as a download. */
  save: async (method: "GET" | "POST", path: string, fallback: string) => {
    const r = await send(method, path);
    const header = r.headers.get("content-disposition") ?? "";
    const encoded = /filename\*=UTF-8''([^;]+)/.exec(header)?.[1];
    const name = encoded ? decodeURIComponent(encoded) : /filename="([^"]+)"/.exec(header)?.[1] ?? fallback;
    const url = URL.createObjectURL(await r.blob());
    Object.assign(document.createElement("a"), { href: url, download: name }).click();
    setTimeout(() => URL.revokeObjectURL(url), 10_000);
  },
};

export const query = (params: Record<string, string | number | null | undefined>) => {
  const q = new URLSearchParams();
  for (const [k, v] of Object.entries(params)) if (v !== null && v !== undefined && v !== "") q.set(k, String(v));
  return q.size ? `?${q}` : "";
};
