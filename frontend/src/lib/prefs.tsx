import { MotionConfig, useReducedMotion } from "framer-motion";
import { createContext, useContext, useEffect, useState, type ReactNode } from "react";

export type Theme = "light" | "dark" | "system";
type Prefs = { theme: Theme; setTheme: (t: Theme) => void; dark: boolean; calm: boolean; setCalm: (c: boolean) => void };
const PrefsContext = createContext<Prefs>(null!);
export const usePrefs = () => useContext(PrefsContext);
/** True when the person, or their device, asked for less movement. */
export const useCalm = () => { const system = useReducedMotion(); return usePrefs().calm || !!system; };

const darkQuery = matchMedia("(prefers-color-scheme: dark)");

export function PrefsProvider({ children }: { children: ReactNode }) {
  const [theme, setTheme] = useState<Theme>(() => (localStorage.getItem("theme") as Theme) || "system");
  const [calm, setCalm] = useState(() => localStorage.getItem("calm") === "1");
  const [system, setSystem] = useState(darkQuery.matches);
  useEffect(() => {
    const on = () => setSystem(darkQuery.matches);
    darkQuery.addEventListener("change", on);
    return () => darkQuery.removeEventListener("change", on);
  }, []);
  const dark = theme === "dark" || (theme === "system" && system);
  useEffect(() => {
    document.documentElement.classList.toggle("dark", dark);
    localStorage.setItem("theme", theme);
    localStorage.setItem("calm", calm ? "1" : "0");
  }, [dark, theme, calm]);
  return (
    <PrefsContext value={{ theme, setTheme, dark, calm, setCalm }}>
      <MotionConfig reducedMotion={calm ? "always" : "user"}>{children}</MotionConfig>
    </PrefsContext>
  );
}
