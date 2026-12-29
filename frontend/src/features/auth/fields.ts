/** Fields that several sign-in forms ask for. */
import type { FormField } from "@/app/form";

export const password: FormField = { name: "password", label: "New password", type: "password", required: true, min: 10, help: "At least 10 characters" };
