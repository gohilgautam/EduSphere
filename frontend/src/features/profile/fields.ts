/** The form for changing your own password. */
import type { FormField } from "@/app/form";

export const PASSWORD: FormField[] = [{ name: "current", label: "Current password", type: "password", required: true }, { name: "password", label: "New password", type: "password", required: true, min: 10, help: "At least 10 characters. Other devices are signed out." }];
