import { Languages } from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { DropdownMenu, DropdownMenuContent, DropdownMenuRadioGroup, DropdownMenuRadioItem, DropdownMenuTrigger } from "@/components/ui/dropdown-menu";
import { LANGUAGES, setLanguage, useLanguage, type Lang } from "@/i18n";

export function LanguageButton() {
  const lang = useLanguage();
  const choose = (to: string) => setLanguage(to as Lang).catch(() => toast.error("Can't reach the server. Check your connection and try again."));
  return <DropdownMenu modal={false}><DropdownMenuTrigger asChild><Button variant="ghost" size="icon" aria-label="Language" title="Language"><Languages /></Button></DropdownMenuTrigger>
    <DropdownMenuContent align="end"><DropdownMenuRadioGroup value={lang} onValueChange={choose}>{Object.entries(LANGUAGES).map(([key, name]) => <DropdownMenuRadioItem key={key} value={key} lang={key} translate="no">{name}</DropdownMenuRadioItem>)}</DropdownMenuRadioGroup></DropdownMenuContent></DropdownMenu>;
}
