/** One home page per role. Every number comes from the server and respects what that role may see. */
import type { ComponentType } from "react";
import { useMeta } from "@/lib/core";
import { Accountant } from "./Accountant";
import { Family } from "./Family";
import { Librarian } from "./Librarian";
import { Principal } from "./Principal";
import { Receptionist } from "./Receptionist";
import { SchoolAdmin } from "./SchoolAdmin";
import { SuperAdmin } from "./SuperAdmin";
import { Teacher } from "./Teacher";
import { Transport } from "./Transport";
import { VicePrincipal } from "./VicePrincipal";
import { Warden } from "./Warden";

const BY_ROLE: Record<string, ComponentType> = {
  super_admin: SuperAdmin, school_admin: SchoolAdmin, principal: Principal, vice_principal: VicePrincipal, accountant: Accountant, teacher: Teacher, receptionist: Receptionist,
  librarian: Librarian, transport_manager: Transport, hostel_warden: Warden, parent: Family, student: Family,
};

export default function Dashboard() {
  const { user, school } = useMeta();
  const View = BY_ROLE[user.role];
  return <View key={school?.id} />;
}
