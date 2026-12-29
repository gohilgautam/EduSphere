import { Link } from "react-router-dom";
import { LanguageButton } from "@/app/LanguageButton";
import { ThemeButton } from "@/app/ThemeButton";
import { Logo } from "@/app/kit";
import { Button } from "@/components/ui/button";
import { RolePicker } from "./RolePicker";

export default function Demo() {
  return <main className="mx-auto min-h-dvh max-w-6xl px-5 py-6"><div className="flex items-center gap-2"><Link to="/" aria-label="EduSphere home" className="mr-auto"><Logo /></Link><LanguageButton /><ThemeButton /><Button variant="outline" asChild><Link to="/login">Sign in</Link></Button></div>
    <h1 className="mt-14 text-3xl font-semibold">Explore the demo school</h1><p className="mt-2 mb-8 max-w-2xl text-muted-foreground">Choose a role to open its dashboard. Greenfield International School and everyone in it are fictional, so you can click, edit and approve freely.</p><RolePicker /></main>;
}
