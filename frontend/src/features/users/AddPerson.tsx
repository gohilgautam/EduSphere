import { useState } from "react";
import { api } from "@/api";
import { Choice, SmartForm, type FormField, type Step } from "@/app/form";
import { Hint, Loading, Modal } from "@/app/kit";
import { Label } from "@/components/ui/label";
import { title, useMeta, useRows, useRun } from "@/lib/core";

const ROLES = ["student", "parent", "teacher", "vice_principal", "accountant", "receptionist", "librarian", "transport_manager", "hostel_warden"];

const ABOUT: Record<string, string> = {
  student: "Makes the student's record and their account.", parent: "Links the account to their child.", school_admin: "Runs one school. Only a super administrator can add one.",
};

const from = (kind: string, name: string, label: string, more: Partial<FormField> = {}): FormField => ({ name, label, type: "ref", ref: kind, source: `/register/${kind}`, ...more });
const NAME: FormField = { name: "full_name", label: "Full name", type: "string", required: true, min: 2 };
const PHONE: FormField = { name: "phone", label: "Phone", type: "tel", help: "With country code, for example +919876543210" };
const EMAIL: FormField = { name: "email", label: "Email", type: "email" };

/** The details each role needs. `linked` means the student or staff record is already there. */
function details(role: string, linked: boolean): FormField[] {
  if (role === "school_admin") return [NAME, EMAIL, PHONE];
  if (role === "parent") return [from("children", "student_id", "Child", { required: true, help: "Add another child later with Link child" }), { name: "relationship", label: "Relationship", type: "choice", choices: ["mother", "father", "guardian", "other"], required: true }, NAME, PHONE, EMAIL];
  if (role === "student") return linked ? [from("students", "record_id", "Student", { required: true, help: "Only students without an account are listed" })] : [
    NAME, { name: "admission_no", label: "Admission number", type: "string", required: true }, from("sections", "section_id", "Section", { required: true }),
    { name: "date_of_birth", label: "Date of birth", type: "date" }, { name: "gender", label: "Gender", type: "choice", choices: ["female", "male", "other"] }, { name: "blood_group", label: "Blood group", type: "string" },
    { name: "admitted_on", label: "Admitted on", type: "date" }, PHONE, EMAIL, { name: "address", label: "Address", type: "text" }];
  const own = role === "teacher" ? [from("class-teacher", "class_section_id", "Class teacher of", { help: "Only sections without a class teacher are listed" })]
    : role === "hostel_warden" ? [from("hostels", "hostel_id", "Hostel", { help: "Only hostels without a warden are listed" })] : [];
  return linked ? [from("staff", "record_id", "Staff member", { required: true, help: "Only staff without an account are listed" }), ...own] : [
    NAME, { name: "employee_no", label: "Employee number", type: "string", required: true }, { name: "position", label: "Position", type: "string", required: true, default: title(role) },
    { name: "department", label: role === "teacher" ? "Subject or department" : "Department", type: "string" }, ...own, { name: "joined_on", label: "Joined on", type: "date" }, PHONE, EMAIL];
}

/** Add an account: choose the role, and the form below asks for what that role needs. */
export function AddPerson({ onClose }: { onClose: () => void }) {
  const { user, school } = useMeta(), run = useRun();
  const boss = user.role === "super_admin";
  const schools = useRows("schools", { size: 200, sort: "name" }, boss), open = schools.items.filter((s) => s.is_active);
  const [picked, setPicked] = useState("");
  const [role, setRole] = useState("");
  const [linked, setLinked] = useState(false);
  const roles = [...ROLES, ...(boss || user.role === "school_admin" ? ["principal"] : []), ...(boss ? ["school_admin"] : [])];
  // A super administrator picks the school a new account belongs to. For everyone else it's always their own.
  const schoolId = !boss ? undefined : picked || (school ? String(school.id) : open.length === 1 ? String(open[0].id) : "");
  const recorded = role && !["parent", "school_admin"].includes(role);
  const steps: Step[] = [
    { name: "Details", fields: details(role, linked).map((f) => (f.source && boss ? { ...f, school: () => schoolId || null } : f)) },
    { name: "Sign-in", fields: [{ name: "username", label: "Username", type: "string", required: true, min: 3, help: "Letters, numbers, dots, dashes and @" }, { name: "password", label: "First password", type: "password", min: 10, help: "At least 10 characters. Give it to them privately" }] }];
  return <Modal heading="Add account" about="Choose a role first. The form changes to match it." wide onClose={onClose}>
    {boss && schools.loading ? <Loading /> : <div className="grid gap-5">
      <div className="grid gap-4 sm:grid-cols-2">
        {boss && <div className="grid gap-1.5 sm:col-span-2"><Label htmlFor="person-school">School</Label><Choice id="person-school" value={schoolId!} options={open.map((s) => String(s.id))} names={Object.fromEntries(open.map((s) => [s.id, `${s.code} (${s.name})`]))} onChange={setPicked} /></div>}
        <div className="grid content-start gap-1.5"><Label htmlFor="person-role">Role</Label><Choice id="person-role" value={role} options={roles} onChange={setRole} /></div>
        {recorded && <div className="grid content-start gap-1.5"><Label htmlFor="person-record">{role === "student" ? "Student record" : "Staff record"}</Label><Choice id="person-record" value={linked ? "old" : "new"} options={["new", "old"]} names={{ new: "Make a new record", old: "Already in the list" }} onChange={(v) => setLinked(v === "old")} /></div>}
      </div>
      {role && (!boss || schoolId) ? <div>{ABOUT[role] && <Hint>{ABOUT[role]}</Hint>}
        <SmartForm key={`${role} ${recorded && linked} ${schoolId}`} steps={steps} submit="Add account" onSubmit={async (v) => { if (await run(() => api.post("/register", { role, ...v }, schoolId), "Account added")) onClose(); }} /></div>
        : <p className="rounded-xl bg-muted p-4 text-sm text-muted-foreground">{role ? "Choose a school to continue." : "Choose a role to continue."}</p>}</div>}</Modal>;
}
