import { Moon, Sun } from "lucide-react";
import { Button } from "@/components/ui/button";
import { usePrefs } from "@/lib/prefs";

export function ThemeButton() {
  const { dark, setTheme } = usePrefs();
  const name = dark ? "Use light mode" : "Use dark mode";
  return <Button variant="ghost" size="icon" aria-label={name} title={name} onClick={() => setTheme(dark ? "light" : "dark")}>{dark ? <Sun /> : <Moon />}</Button>;
}
