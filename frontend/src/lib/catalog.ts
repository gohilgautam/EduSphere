import {
  Activity, Armchair, Award, CalendarClock, CalendarPlus, CircleHelp, FileSignature, HeartPulse, ListChecks, MessageSquareWarning, MessagesSquare, NotebookPen, PartyPopper, Target, ArrowLeftRight, BadgeCheck, Banknote, BarChart3, BedDouble, Bell, BookOpen, BookOpenCheck, Boxes, Building2, Bus, CalendarCheck,
  CalendarDays, CalendarRange, ClipboardList, Clock, Contact, CreditCard, DatabaseBackup, FileSpreadsheet, FileText, GraduationCap, IdCard,
  KeyRound, Landmark, LayoutDashboard, LibraryBig, LockKeyhole, LogIn, Megaphone, MonitorPlay, MonitorSmartphone, Presentation, Receipt, School,
  Settings, ShieldCheck, UserCheck, UserPlus, Users, UsersRound, Wallet, type LucideIcon,
} from "lucide-react";

export const ICONS: Record<string, LucideIcon> = {
  dashboard: LayoutDashboard, school_profile: School, users: UsersRound, academic_years: CalendarRange, branches: Building2,
  admissions: UserPlus, students: GraduationCap, student_attendance: CalendarCheck, promotion: ArrowLeftRight, certificates: IdCard,
  classes: Presentation, subjects: BookOpen, timetables: Clock, homework: ClipboardList, online_learning: MonitorPlay, examinations: FileText,
  results: FileSpreadsheet, staff: Contact, staff_attendance: UserCheck, leave: Armchair, payroll: Banknote, fees: Wallet, payments: CreditCard,
  ledger: Receipt, accounting: Landmark, library: LibraryBig, transport: Bus, hostel: BedDouble, inventory: Boxes, visitors: Users,
  parent_portal: UsersRound, student_portal: BookOpenCheck, teacher_portal: Presentation, notifications: Bell, events: CalendarDays,
  login: LogIn, registration: BadgeCheck, rbac: ShieldCheck, password_recovery: KeyRound, verification: BadgeCheck, sessions: MonitorSmartphone,
  student_leave: CalendarPlus, health: HeartPulse, behavior: Award, lesson_plans: NotebookPen, quizzes: ListChecks, doubts: CircleHelp, planner: Target,
  activities: PartyPopper, messages: MessagesSquare, meetings: CalendarClock, consent: FileSignature, helpdesk: MessageSquareWarning, logs: Activity, login_protection: LockKeyhole, backup: DatabaseBackup,
};

/** The sidebar. Every module belongs to one group; anything missing here would fall under Settings. */
export const NAV: { name: string; icon: LucideIcon; keys: string[] }[] = [
  { name: "Students", icon: GraduationCap, keys: ["students", "admissions", "promotion", "certificates", "health", "behavior"] }, { name: "Teachers and staff", icon: Contact, keys: ["staff", "leave", "payroll"] },
  { name: "Attendance", icon: CalendarCheck, keys: ["student_attendance", "student_leave", "staff_attendance"] }, { name: "Academics", icon: BookOpen, keys: ["planner", "classes", "subjects", "timetables", "lesson_plans", "homework", "online_learning", "doubts"] },
  { name: "Examinations", icon: FileText, keys: ["examinations", "quizzes", "results"] }, { name: "Finance", icon: Wallet, keys: ["fees", "payments", "ledger", "accounting"] },
  { name: "Library", icon: LibraryBig, keys: ["library"] }, { name: "Transport", icon: Bus, keys: ["transport"] }, { name: "Campus services", icon: Building2, keys: ["activities", "hostel", "inventory", "visitors"] },
  { name: "Communication", icon: Megaphone, keys: ["messages", "notifications", "events", "meetings", "consent", "helpdesk"] }, { name: "Reports", icon: BarChart3, keys: [] },
  { name: "Settings", icon: Settings, keys: ["school_profile", "users", "academic_years", "branches", "registration", "rbac", "login_protection", "logs", "backup"] },
];
export const groupOf = (key: string) => NAV.find((g) => g.keys.includes(key)) ?? NAV.at(-1)!;

/** Module names for the public page, where nobody is signed in yet. */
export const AREAS: { name: string; about: string; modules: [string, string][] }[] = [
  { name: "Administration", about: "Set up schools, campuses, terms and accounts.", modules: [["dashboard", "Admin dashboard"], ["school_profile", "School profile"], ["users", "Users and roles"], ["academic_years", "Academic years and terms"], ["branches", "Branch management"]] },
  { name: "Students", about: "Follow each student from application to leaving certificate.", modules: [["admissions", "Admissions and registration"], ["students", "Student profiles"], ["student_attendance", "Student attendance"], ["promotion", "Promotion and transfer"], ["certificates", "ID cards and certificates"], ["student_leave", "Student leave"], ["health", "Health records"], ["behavior", "Behavior and badges"]] },
  { name: "Academics", about: "Plan lessons, set work, run exams and publish results.", modules: [["classes", "Classes and sections"], ["subjects", "Subjects"], ["timetables", "Timetables"], ["homework", "Homework and assignments"], ["online_learning", "Online learning"], ["examinations", "Examinations"], ["results", "Results and report cards"], ["lesson_plans", "Lesson planner"], ["quizzes", "Quizzes and question bank"], ["doubts", "Questions to teachers"], ["planner", "Study planner"]] },
  { name: "Staff", about: "Keep staff records, attendance, leave and pay together.", modules: [["staff", "Staff profiles"], ["staff_attendance", "Staff attendance"], ["leave", "Leave management"], ["payroll", "Payroll and salaries"]] },
  { name: "Finance", about: "Bill classes, take payments and prepare statements.", modules: [["fees", "Fees"], ["payments", "Online payments"], ["ledger", "Income and expenses"], ["accounting", "Accounting and reports"]] },
  { name: "Operations", about: "Run the library, buses, hostel, stores and front desk.", modules: [["library", "Library"], ["transport", "Transport and GPS tracking"], ["hostel", "Hostel"], ["inventory", "Inventory and assets"], ["visitors", "Visitor management"], ["activities", "Clubs and activities"]] },
  { name: "Communication", about: "Give each person their own portal and keep them informed.", modules: [["parent_portal", "Parent portal"], ["student_portal", "Student portal"], ["teacher_portal", "Teacher portal"], ["notifications", "Notifications"], ["events", "Events and announcements"], ["messages", "Messages"], ["meetings", "Parent-teacher meetings"], ["consent", "Consent forms"], ["helpdesk", "Complaints and suggestions"]] },
  { name: "Security", about: "Control access and see who changed what.", modules: [["login", "Login and logout"], ["registration", "Registration and activation"], ["rbac", "Role-based access control"], ["password_recovery", "Password recovery"], ["verification", "Email and mobile verification"], ["sessions", "Sessions and devices"], ["logs", "Login and activity logs"], ["login_protection", "Failed login protection"], ["backup", "Backup and recovery"]] },
];

export const ROLES: [string, string, string][] = [
  ["super_admin", "Super administrator", "Sets up schools and their administrators"], ["school_admin", "School administrator", "Runs accounts, settings and operations"],
  ["principal", "Principal", "Approves marks, leave and admissions"], ["vice_principal", "Vice principal", "Oversees classes, timetables and exams"],
  ["accountant", "Accountant", "Handles fees, payments and payroll"], ["teacher", "Teacher", "Takes attendance, sets work and enters marks"],
  ["receptionist", "Receptionist", "Handles inquiries, admissions and visitors"], ["librarian", "Librarian", "Manages the catalog, loans and fines"],
  ["transport_manager", "Transport manager", "Plans routes, drivers and buses"], ["hostel_warden", "Hostel warden", "Assigns rooms and checks attendance"],
  ["parent", "Parent", "Follows their own children"], ["student", "Student", "Sees lessons, homework and results"],
];
