import { ChevronDown, ChevronLeft, ChevronRight } from "lucide-react";
import type { ComponentProps } from "react";
import { DayPicker } from "react-day-picker";
import { gu } from "react-day-picker/locale/gu";
import { hi } from "react-day-picker/locale/hi";
import { language } from "@/i18n";
import { cn } from "@/lib/utils";

const nav = "grid size-8 place-items-center rounded-md border bg-card hover:bg-accent disabled:opacity-40 focus-visible:ring-3 focus-visible:ring-ring/50 focus-visible:outline-none";
export function Calendar({ className, ...props }: ComponentProps<typeof DayPicker>) {
  return <DayPicker locale={{ en: undefined, hi, gu }[language()]} showOutsideDays weekStartsOn={1} className={cn("w-fit", className)} classNames={{
    months: "relative", month: "grid gap-3", nav: "absolute inset-x-0 top-0 flex h-8 items-center justify-between", button_previous: nav, button_next: nav,
    month_caption: "flex h-8 items-center justify-center text-sm font-semibold", caption_label: "inline-flex items-center gap-1", dropdowns: "z-10 flex gap-2", dropdown_root: "relative rounded-md px-1.5 py-0.5 has-focus-visible:ring-3 has-focus-visible:ring-ring/50 hover:bg-accent", dropdown: "absolute inset-0 cursor-pointer bg-popover opacity-0",
    month_grid: "w-full border-collapse", weekday: "pb-1.5 text-xs font-medium text-muted-foreground", day: "p-0 text-center text-sm", outside: "text-muted-foreground/60", disabled: "opacity-35",
    day_button: "relative mx-auto my-px grid size-9 place-items-center rounded-md hover:bg-accent focus-visible:ring-3 focus-visible:ring-ring/50 focus-visible:outline-none",
    today: "font-bold text-link", selected: "[&>button]:bg-primary [&>button]:text-white [&>button]:hover:bg-primary",
  }} components={{ Chevron: ({ orientation }) => { const I = orientation === "left" ? ChevronLeft : orientation === "right" ? ChevronRight : ChevronDown; return <I className={orientation === "down" ? "size-3.5 opacity-60" : "size-4"} aria-hidden />; } }} {...props} />;
}
