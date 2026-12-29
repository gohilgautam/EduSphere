/** The screens each module adds to its lists. */
import type { ComponentType } from "react";
import { Panel } from "@/app/kit";
import { Statement } from "@/features/accounting/Statement";
import { Activities } from "@/features/activities/Activities";
import { rollCall } from "@/features/attendance/RollCall";
import { Backups } from "@/features/backup/Backups";
import { Badges } from "@/features/behavior/Badges";
import { DigitalId } from "@/features/certificates/DigitalId";
import { SignForms } from "@/features/consent/SignForms";
import { Syllabus } from "@/features/lesson_plans/Syllabus";
import { BookMeeting } from "@/features/meetings/BookMeeting";
import { OfferTimes } from "@/features/meetings/OfferTimes";
import { ChatPage } from "@/features/messages/Chat";
import { InboxPage } from "@/features/notifications/Inbox";
import { SendMessage } from "@/features/notifications/SendMessage";
import { RunPayroll } from "@/features/payroll/RunPayroll";
import { Planner } from "@/features/planner/Planner";
import { MyQuizzes } from "@/features/quizzes/MyQuizzes";
import { NeedsHelp } from "@/features/results/NeedsHelp";
import { ReportCards } from "@/features/results/ReportCards";
import { Branches } from "@/features/schools/Branches";
import { MoveStudents } from "@/features/students/MoveStudents";
import { CoverLessons } from "@/features/timetables/CoverLessons";
import { Week } from "@/features/timetables/Week";
import { LiveBuses } from "@/features/transport/LiveBuses";
import { LockedAccounts } from "@/features/users/LockedAccounts";
import { Permissions } from "@/features/users/Permissions";
import { Registrations } from "@/features/users/Registrations";

/** Lists a family doesn't see as tables, because a screen here replaces them. */
export const FAMILY_HIDES = new Set(["meeting_slots", "consent_forms", "consent_replies", "quizzes", "clubs", "club_members", "event_signups", "achievements"]);

export type PanelInfo = { name: string; view: ComponentType; needs?: string; roles?: string[]; not?: string[]; first?: boolean };

export const CLASSROOM: Record<string, PanelInfo[]> = {
  messages: [{ name: "Chats", view: ChatPage, first: true }],
  meetings: [{ name: "Book a meeting", view: BookMeeting, roles: ["parent"], first: true }, { name: "Offer times", view: OfferTimes, needs: "create", not: ["parent", "student"] }],
  consent: [{ name: "Forms to sign", view: SignForms, roles: ["parent"], first: true }],
  quizzes: [{ name: "My quizzes", view: MyQuizzes, roles: ["student"], first: true }],
  lesson_plans: [{ name: "Syllabus progress", view: Syllabus }],
  planner: [{ name: "Planner", view: Planner, first: true }],
  activities: [{ name: "Join in", view: Activities, roles: ["student"], first: true }],
  behavior: [{ name: "Badges", view: Badges, roles: ["parent", "student"], first: true }],
  certificates: [{ name: "Digital ID", view: DigitalId, roles: ["student"], first: true }],
};

/** Extra tabs by module. `needs` is the action required to see the tab; `first` puts it before the lists. */
export const PANELS: Record<string, PanelInfo[]> = {
  ...CLASSROOM,
  branches: [{ name: "Compare", view: Branches }],
  registration: [{ name: "Waiting for activation", view: Registrations }],
  student_attendance: [{ name: "Take attendance", view: rollCall("student"), needs: "create", first: true }],
  staff_attendance: [{ name: "Take attendance", view: rollCall("staff"), needs: "create", first: true }],
  hostel: [{ name: "Take attendance", view: rollCall("hostel"), needs: "create" }],
  promotion: [{ name: "Move students", view: MoveStudents, first: true }],
  timetables: [{ name: "Week", view: Week, first: true }, { name: "Cover", view: CoverLessons, needs: "edit" }],
  results: [{ name: "Report cards", view: ReportCards, first: true }, { name: "Need help", view: NeedsHelp, not: ["parent", "student"] }],
  payroll: [{ name: "Create payslips", view: RunPayroll, needs: "create" }],
  accounting: [{ name: "Statement", view: Statement }],
  transport: [{ name: "Live positions", view: () => <Panel heading="Latest bus positions"><LiveBuses /></Panel> }],
  notifications: [{ name: "Inbox", view: InboxPage, first: true }, { name: "Send", view: SendMessage, needs: "create" }],
  rbac: [{ name: "Permissions", view: Permissions }],
  login_protection: [{ name: "Failed sign-ins", view: LockedAccounts }],
  backup: [{ name: "Backups", view: Backups }],
};
