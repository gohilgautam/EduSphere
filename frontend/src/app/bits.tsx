/** Small pieces that several features share. */
import type { ReactNode } from "react";
import type { FormField } from "@/app/form";
import { Label } from "@/components/ui/label";

export const hm = (v: string) => v.slice(0, 5);
export const Name = ({ children }: { children: ReactNode }) => <span className="font-semibold" translate="no">{children}</span>;
export const CHILD: FormField = { name: "student_id", label: "Child", type: "ref", ref: "students", source: "/my/students/options", required: true };
export const Bar = ({ children }: { children: React.ReactNode }) => <div className="no-print mb-5 flex flex-wrap items-end gap-3">{children}</div>;
export const Pick = ({ label, children }: { label: string; children: React.ReactNode }) => <div className="grid w-full gap-1.5 sm:w-64"><Label>{label}</Label>{children}</div>;
