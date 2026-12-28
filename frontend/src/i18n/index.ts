/** Hindi and Gujarati. Text is written in English in the code and looked up here as it is shown. */
import { useSyncExternalStore } from "react";

export const LANGUAGES = { en: "English", hi: "हिन्दी", gu: "ગુજરાતી" } as const;
export type Lang = keyof typeof LANGUAGES;
type Words = Record<string, string>;
const FILES: Record<Exclude<Lang, "en">, () => Promise<{ default: Words }>> = { hi: () => import("./hi.json"), gu: () => import("./gu.json") };

type Pattern = { test: RegExp; kinds: Record<string, string>; order: string[]; to: string; asked: boolean };
let lang: Lang = "en";
let exact = new Map<string, string>(), lower = new Map<string, string>(), patterns: Pattern[] = [], cache = new Map<string, string>();
const listeners = new Set<() => void>();

const escape = (s: string) => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
/** "{0}" is any text, "{0#}" starts with a number, such as a date or a price, and "{0!}" is a word from the dictionary. A leading "!" is used only when code calls t(). */
function pattern(from: string, to: string): Pattern {
  const kinds: Record<string, string> = {}, order: string[] = [], asked = from[0] === "!";
  const source = (asked ? from.slice(1) : from).split(/(\{\d[!#]?\})/).map((part) => {
    const hole = /^\{(\d)([!#]?)\}$/.exec(part);
    if (!hole) return escape(part);
    kinds[hole[1]] = hole[2]; order.push(hole[1]);
    return "(.+?)";
  }).join("");
  return { test: new RegExp(`^${source}$`, "s"), kinds, order, to, asked };
}

/** A known word. A single item can use the word for its list, such as "student profile" for "Student profiles". */
function word(s: string): string | undefined {
  const l = s.toLowerCase();
  return exact.get(s) ?? lower.get(l) ?? lower.get(`${l}s`) ?? lower.get(`${l}es`) ?? lower.get(l.replace(/y$/, "ies"));
}

function find(s: string, asked: boolean): string {
  const known = word(s);
  if (known !== undefined) return known;
  for (const p of patterns) {
    const m = (asked || !p.asked) && p.test.exec(s);
    if (!m) continue;
    const parts: Words = {};
    const fits = p.order.every((n, i) => {
      const part = m[i + 1], known = word(part);
      parts[n] = known ?? part;
      return p.kinds[n] === "!" ? known !== undefined : p.kinds[n] === "#" ? /^[^a-z]{0,8}\d.{0,24}$/i.test(part) : true;
    });
    if (fits) return p.to.replace(/\{(\d)\}/g, (_, n: string) => parts[n]);
  }
  return s;
}

function lookUp(text: string, asked: boolean): string {
  if (lang === "en" || !/[a-z]/i.test(text)) return text;
  const key = (asked ? "!" : " ") + text, had = cache.get(key);
  if (had !== undefined) return had;
  const [, before, s, after] = /^(\s*)([\s\S]*?)(\s*)$/.exec(text)!;
  const found = before + find(s, asked) + after;
  if (cache.size > 5000) cache.clear();
  cache.set(key, found);
  return found;
}
/** Translate text that isn't shown through JSX, or that joins a verb and a name. */
export const t = (text: string) => lookUp(text, true);

const SPOKEN = ["aria-label", "placeholder", "title", "alt"];
/** Translate what an element shows. Used by the JSX runtime for every element. Add translate="no" to leave people's own text alone. */
export function localize(props: any): any {
  if (lang === "en" || !props || props.translate === "no") return props;
  let next = props;
  const set = (name: string, value: unknown) => { if (next === props) next = { ...props }; next[name] = value; };
  for (const name of SPOKEN) if (typeof props[name] === "string") { const to = lookUp(props[name], false); if (to !== props[name]) set(name, to); }
  const { children } = props;
  if (typeof children === "string") { const to = lookUp(children, false); if (to !== children) set("children", to); }
  else if (Array.isArray(children) && children.some((c) => typeof c === "string")) set("children", children.map((c) => (typeof c === "string" ? lookUp(c, false) : c)));
  return next;
}

export const language = () => lang;
/** The language for dates and numbers. English follows the device. */
export const locale = () => (lang === "en" ? undefined : `${lang}-IN`);
export const useLanguage = () => useSyncExternalStore((on) => { listeners.add(on); return () => listeners.delete(on); }, language);

/** Load a language and show it. Stays on the current one when the words can't be loaded. */
export async function setLanguage(to: Lang) {
  const words = to === "en" ? {} : (await FILES[to]()).default;
  const entries = Object.entries(words), whole = entries.filter(([from]) => !from.includes("{"));
  lang = to; cache = new Map(); exact = new Map(whole); lower = new Map(whole.map(([from, w]) => [from.toLowerCase(), w]));
  patterns = entries.filter(([from]) => from.includes("{")).map(([from, w]) => pattern(from, w));
  document.documentElement.lang = to;
  localStorage.setItem("lang", to);
  listeners.forEach((on) => on());
}
/** The language chosen last time, before the first page is shown. */
export async function startLanguage() {
  const saved = localStorage.getItem("lang");
  if (saved && saved !== "en" && saved in FILES) await setLanguage(saved as Lang).catch(() => {});
}
