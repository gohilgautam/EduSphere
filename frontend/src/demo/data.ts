/**
 * Fictional records for demo mode: one invented school with 2,458 students and 126 teachers.
 * Everything is generated in the browser from fixed rules, so the figures agree with each other on every page.
 */
import type { Row } from "@/api";

export const SCHOOL = { id: 1, name: "Greenfield International School", code: "GREENFIELD", currency: "INR", timezone: "Asia/Kolkata" };
export const STUDENTS = 2458;
const TEACHERS = 126;

// --- Dates. The demo's "today" is never a Sunday, so there is always a school day to show. ---
const pad = (n: number) => String(n).padStart(2, "0");
export const iso = (d: Date) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
const base = new Date();
if (base.getDay() === 0) base.setDate(base.getDate() - 1);
export const TODAY = iso(base);
export const day = (offset: number) => iso(new Date(base.getFullYear(), base.getMonth(), base.getDate() + offset));
const at = (offset: number, h: number, m = 0) => new Date(base.getFullYear(), base.getMonth(), base.getDate() + offset, h, m).toISOString();
/** A time earlier today, never in the future. */
const recent = (minutes: number) => new Date(Date.now() - minutes * 60_000).toISOString();
export const weekday = (d: string) => new Date(`${d}T00:00:00`).toLocaleDateString("en-GB", { weekday: "long" });
/** School days up to and including today, oldest first. */
export const schoolDays = (n: number) => { const out: string[] = []; for (let i = 0; out.length < n; i--) if (weekday(day(i)) !== "Sunday") out.unshift(day(i)); return out; };
const seedOf = (s: string) => { let h = 2166136261; for (let i = 0; i < s.length; i++) h = Math.imul(h ^ s.charCodeAt(i), 16777619); return h >>> 0; };
/** Repeatable "random" number from 0 up to n. */
export const pick = (n: number, ...key: (string | number)[]) => { let h = seedOf(key.join("|")); h = Math.imul(h ^ (h >>> 15), 2246822507); h = Math.imul(h ^ (h >>> 13), 3266489909); return ((h ^ (h >>> 16)) >>> 0) % n; };
const from = <T,>(list: readonly T[], ...key: (string | number)[]) => list[pick(list.length, ...key)];

// --- Names ---
const GIRLS = "Aadhya Ananya Diya Isha Kavya Meera Myra Navya Nisha Pari Priya Riya Saanvi Sara Shreya Tara Zoya Amelia Charlotte Emma Grace Hannah Leela Maya Olivia Sofia Aisha Fatima Anika Ira".split(" ");
const BOYS = "Aarav Aditya Arjun Dev Dhruv Ishaan Kabir Karan Krish Neel Nikhil Rohan Rudra Samar Vihaan Vivaan Yash Zayan Adam Daniel Ethan Leo Lucas Noah Ryan Samuel Omar Imran Aryan Veer".split(" ");
const LAST = "Sharma Patel Iyer Nair Mehta Kapoor Reddy Bose Shah Verma Joshi Rao Khan Singh Desai Menon Pillai Chopra Gupta Malhotra Banerjee Kulkarni Bhat Saxena Ali Fernandes D'Souza Thomas Mathew Das Ghosh Sethi Arora Trivedi Chauhan Naidu Mistry Parikh Ahuja Walker Bennett Clarke Hughes Parker".split(" ");
const STREETS = ["Lake View Road", "Station Road", "Park Avenue", "Garden Lane", "Hill Street", "Temple Road", "River Walk", "Orchard Road"];
/** Starts with 5, which no Indian mobile number does, so it can't reach a real person. */
const phone = (...key: (string | number)[]) => `+91 5${pad(pick(100, "p1", ...key))}${pick(10, "p2", ...key)} ${String(pick(1e6, "p3", ...key)).padStart(6, "0")}`;
const mail = (name: string, n: number) => `${name.toLowerCase().replace(/[^a-z ]/g, "").replace(/ /g, ".")}${n}@greenfield.example`;

let clock = 0;
const make = (rows: Omit<Row, "id">[]): Row[] => rows.map((r, i) => ({ school_id: 1, created_at: at(-30 - (i % 200), 10, ++clock % 60), ...r, id: i + 1 }));

// --- People and classes ---
const SUBJECTS = [["English", "ENG"], ["Mathematics", "MAT"], ["Science", "SCI"], ["Social Studies", "SST"], ["Hindi", "HIN"], ["Computer Science", "CSC"], ["Art", "ART"], ["Physical Education", "PED"], ["Music", "MUS"]];
const SECTIONS = 72;
export const sectionOf = (student: number) => Math.floor(((student - 1) * SECTIONS) / STUDENTS) + 1;
const PER_SUBJECT = TEACHERS / SUBJECTS.length;
/** The teacher of a subject in a section. Chosen so that nobody is ever booked twice at the same time. */
export const teacherOf = (section: number, subject: number) => 1 + (subject - 1) * PER_SUBJECT + ((section - 1) % PER_SUBJECT);
/** Staff ids for the people you can view the demo as. */
export const ME = { teacher: 16, principal: 127, vice_principal: 128, school_admin: 129, accountant: 130, receptionist: 131, librarian: 132, transport_manager: 133, hostel_warden: 134 } as const;
const OFFICE: [string, string, string][] = [
  ["Eleanor Hughes", "Principal", "Leadership"], ["Rajiv Menon", "Vice principal", "Leadership"], ["Anita Desai", "School administrator", "Administration"], ["Vikram Shah", "Senior accountant", "Finance"],
  ["Nadia Khan", "Front desk officer", "Administration"], ["Thomas Bennett", "Librarian", "Library"], ["Marcus Clarke", "Transport manager", "Transport"], ["Meera Joshi", "Hostel warden", "Hostel"],
  ["Sunita Rao", "School nurse", "Health"], ["Imran Ali", "Lab assistant", "Science"], ["Leela Thomas", "Counselor", "Student support"], ["Karan Malhotra", "IT administrator", "Technology"],
];
/** Named people who have a portrait. */
export const PORTRAIT: Record<number, number> = { 16: 1, 127: 15, 128: 4, 129: 11, 130: 12, 131: 9, 132: 6, 133: 14, 134: 13, 1: 7, 2: 2, 3: 3, 4: 8, 15: 5, 17: 10, 30: 16 };
const FIXED: Record<number, string> = { 16: "Priya Nair", 1: "Sara Fernandes", 2: "Daniel Naidu", 3: "Grace Parker", 4: "Omar Sethi", 15: "Maya Iyer", 17: "Adam Walker", 30: "Samuel Thomas" };
const kids: Record<number, [string, "male" | "female"]> = { 991: ["Aarav Sharma", "male"], 1502: ["Diya Sharma", "female"] };
export const CHILDREN = [991, 1502];

const cache = new Map<string, Row[]>();
const tuition = (level: number) => 9000 + level * 900;
/** Exactly 128 of 2,458 students are away today, which is 94.8% present. */
export const attendance = (student: number, date: string): string => {
  const away = date === TODAY ? 128 : 104 + pick(76, "away", date), rank = (student * 7919 + (date === TODAY ? 0 : pick(STUDENTS, date))) % STUDENTS;
  return rank < away ? (rank % 6 === 0 ? "excused" : "absent") : rank < away + 62 ? "late" : "present";
};
export const PAPER_SUBJECTS = 6;
export const score = (student: number, subject: number, exam: number) => Math.min(99, Math.max(24, 46 + pick(38, "able", student) + pick(21, "sub", student, subject) - 6 + pick(9, exam, student, subject) - 4));

const BOOKS: [string, string, string][] = [
  ["The Jungle Book", "Rudyard Kipling", "Fiction"], ["Malgudi Days", "R. K. Narayan", "Fiction"], ["Treasure Island", "Robert Louis Stevenson", "Fiction"], ["Pride and Prejudice", "Jane Austen", "Fiction"], ["Oliver Twist", "Charles Dickens", "Fiction"], ["Gitanjali", "Rabindranath Tagore", "Poetry"],
  ["Little Women", "Louisa May Alcott", "Fiction"], ["The Time Machine", "H. G. Wells", "Science fiction"], ["Around the World in Eighty Days", "Jules Verne", "Science fiction"], ["The Secret Garden", "Frances Hodgson Burnett", "Fiction"], ["Black Beauty", "Anna Sewell", "Fiction"], ["Frankenstein", "Mary Shelley", "Fiction"],
  ["On the Origin of Species", "Charles Darwin", "Science"], ["The Story of My Experiments with Truth", "M. K. Gandhi", "Biography"], ["The Discovery of India", "Jawaharlal Nehru", "History"], ["Relativity", "Albert Einstein", "Science"], ["Panchatantra", "Vishnu Sharma", "Folk tales"], ["Aesop's Fables", "Aesop", "Folk tales"],
  ["Oxford School Atlas", "Oxford University Press", "Reference"], ["The Elements of Style", "William Strunk Jr.", "Reference"], ["Euclid's Elements", "Euclid", "Mathematics"], ["Flatland", "Edwin A. Abbott", "Mathematics"], ["Wings of Fire", "A. P. J. Abdul Kalam", "Biography"], ["The Art of War", "Sun Tzu", "History"],
];
const ROUTES = ["Lake View", "Hill Park", "Riverside", "Old Town", "Airport Road", "University Circle", "Garden City", "Market Street", "Railway Colony", "Green Acres", "Sunrise Hills", "North Gate"];
const income: [string, number, number][] = [["Transport fees", 1450000, 7], ["Hostel fees", 1180000, 6], ["Facility rental", 145000, 18]];
const expense: [string, number, number][] = [["Salaries", 9240000, 1], ["Utilities", 486000, 9], ["Maintenance", 372000, 14], ["Transport and fuel", 648000, 11], ["Teaching supplies", 295000, 16], ["Cafeteria", 540000, 20]];

const build: Record<string, () => Omit<Row, "id">[]> = {
  schools: () => [{ name: SCHOOL.name, code: SCHOOL.code, motto: "Learn with purpose", address: "14 Orchard Road, Greenfield", phone: phone("school"), email: "office@greenfield.example", website: "https://greenfield.example", logo_url: null, brand_color: "#1d4ed8", currency: "INR", timezone: "Asia/Kolkata", library_fine_per_day: 5, is_active: true },
    { name: "Riverbend Academy", code: "RIVERBEND", motto: "Curious minds", address: "3 River Walk, Riverbend", phone: phone("school2"), email: "office@riverbend.example", website: null, logo_url: null, brand_color: "#047857", currency: "INR", timezone: "Asia/Kolkata", library_fine_per_day: 2, is_active: true }],
  branches: () => [{ name: "Main campus", code: "MAIN", address: "14 Orchard Road, Greenfield", phone: phone("b1"), is_main: true }, { name: "North campus", code: "NORTH", address: "2 Hill Street, Greenfield", phone: phone("b2"), is_main: false }],
  academic_years: () => { const y = base.getMonth() >= 3 ? base.getFullYear() : base.getFullYear() - 1; return [0, 1, 2].map((i) => ({ name: `${y - i}–${String(y - i + 1).slice(2)}`, start_date: `${y - i}-04-01`, end_date: `${y - i + 1}-03-31`, is_active: i === 0 })); },
  terms: () => rows("academic_years").flatMap((y) => { const s = Number(y.start_date.slice(0, 4)); return [["Term 1", `${s}-04-01`, `${s}-09-30`], ["Term 2", `${s}-10-01`, `${s + 1}-03-31`]].map(([name, start_date, end_date]) => ({ academic_year_id: y.id, name, start_date, end_date })); }),
  classes: () => Array.from({ length: 12 }, (_, i) => ({ name: `Grade ${i + 1}`, level: i + 1, branch_id: 1 })),
  sections: () => Array.from({ length: SECTIONS }, (_, i) => ({ class_id: Math.floor(i / 6) + 1, name: "ABCDEF"[i % 6], capacity: 40, class_teacher_id: teacherOf(i + 1, 1 + (Math.floor(i / 14) % 9)) })),
  subjects: () => SUBJECTS.map(([name, code]) => ({ name, code })),
  staff: () => [...Array.from({ length: TEACHERS }, (_, i) => { const id = i + 1, name = FIXED[id] ?? `${from(id % 5 < 3 ? GIRLS : BOYS, "tf", id)} ${from(LAST, "tl", id)}`;
      return { employee_no: `E${String(id).padStart(4, "0")}`, full_name: name, position: `${SUBJECTS[Math.floor(i / PER_SUBJECT)][0]} teacher`, department: SUBJECTS[Math.floor(i / PER_SUBJECT)][0], branch_id: id % 4 ? 1 : 2, phone: phone("t", id), email: mail(name, id), joined_on: day(-200 - pick(3200, "join", id)), status: "active", user_id: id }; }),
    ...OFFICE.map(([full_name, position, department], i) => ({ employee_no: `E${String(TEACHERS + i + 1).padStart(4, "0")}`, full_name, position, department, branch_id: 1, phone: phone("o", i), email: mail(full_name, TEACHERS + i + 1), joined_on: day(-400 - pick(2600, "joino", i)), status: "active", user_id: TEACHERS + i + 1 }))],
  users: () => [...rows("staff").map((s) => ({ branch_id: null, username: s.email.split("@")[0], full_name: s.full_name, role: s.id <= TEACHERS ? "teacher" : (Object.entries(ME).find(([, id]) => id === s.id)?.[0] ?? "receptionist"), email: s.email, phone: s.phone, status: s.id === 41 ? "disabled" : "active", email_verified_at: at(-100, 9), phone_verified_at: null, last_login_at: recent(20 + pick(4000, "seen", s.id)), locked_until: null, failed_attempts: 0 })),
    ...([["Rahul Sharma", "parent", "active"], ["Aarav Sharma", "student", "active"], ["System Administrator", "super_admin", "active"], ["Neha Kapoor", "parent", "pending"], ["Joseph Mathew", "parent", "pending"], ["Ishaan Bose", "student", "pending"]] as const).map(([full_name, role, status], i) => ({ branch_id: null, username: full_name.toLowerCase().replace(" ", "."), full_name, role, email: mail(full_name, i), phone: phone("u", i), status, email_verified_at: null, phone_verified_at: null, last_login_at: status === "active" ? recent(90 + i * 50) : null, locked_until: null, failed_attempts: 0 }))],
  students: () => Array.from({ length: STUDENTS }, (_, i) => { const id = i + 1, girl = pick(100, "g", id) < 48, section = sectionOf(id), level = Math.floor((section - 1) / 6) + 1;
    const [name, gender] = kids[id] ?? [`${from(girl ? GIRLS : BOYS, "f", id)} ${from(LAST, "l", id)}`, girl ? "female" : "male"];
    return { admission_no: `GIS${String(10000 + id)}`, full_name: name, section_id: section, branch_id: pick(100, "b", id) < 72 ? 1 : 2, date_of_birth: `${base.getFullYear() - 5 - level}-${pad(1 + pick(12, "m", id))}-${pad(1 + pick(28, "d", id))}`, gender, phone: phone("s", id), address: `${1 + pick(180, "h", id)} ${from(STREETS, "st", id)}, Greenfield`, blood_group: from(["A+", "B+", "O+", "AB+", "O-", "A-"], "bg", id), admitted_on: day(-60 - pick(330 * level, "adm", id)), status: "active", user_id: null }; }),
  guardians: () => rows("students").map((s) => { const kid = CHILDREN.includes(s.id), father = kid || pick(2, "gu", s.id) === 0, name = kid ? "Rahul Sharma" : `${from(father ? BOYS : GIRLS, "gf", s.id)} ${s.full_name.split(" ").slice(1).join(" ")}`; return { student_id: s.id, name, relationship: father ? "father" : "mother", phone: phone("g", s.id), email: mail(name, s.id), user_id: null }; }),
  applications: () => Array.from({ length: 46 }, (_, i) => { const girl = pick(2, "ag", i) === 0, last = from(LAST, "al", i); return { applicant_name: `${from(girl ? GIRLS : BOYS, "af", i)} ${last}`, date_of_birth: `${base.getFullYear() - 6 - pick(9, "ay", i)}-${pad(1 + pick(12, "am", i))}-${pad(1 + pick(28, "ad", i))}`, gender: girl ? "female" : "male", class_id: 1 + pick(10, "ac", i), guardian_name: `${from(BOYS, "agn", i)} ${last}`, guardian_phone: phone("a", i), guardian_email: mail(`${last} family`, i), notes: null, status: i < 9 ? (i % 4 === 2 ? "approved" : "pending") : from(["enrolled", "enrolled", "approved", "rejected", "enrolled"], "as", i), created_at: i < 2 ? recent(40 + i * 130) : at(-i, 11, i) }; }),
  student_attendance: () => schoolDays(3).reverse().flatMap((date) => rows("students").map((s) => ({ student_id: s.id, date, status: attendance(s.id, date), note: null }))),
  student_movements: () => Array.from({ length: 18 }, (_, i) => { const id = 40 + pick(2300, "mv", i), to = sectionOf(id); return { student_id: id, kind: i % 3 ? "section change" : "promotion", from_section_id: i % 3 ? (to % 6 ? to + 1 : to - 1) : Math.max(1, to - 6), to_section_id: to, date: day(-6 - i * 5), note: i % 3 ? "Requested by family" : "Annual promotion" }; }),
  certificates: () => Array.from({ length: 24 }, (_, i) => ({ student_id: 1 + pick(STUDENTS, "ce", i), kind: from(["id card", "id card", "enrollment certificate", "character certificate"], "ck", i), serial_no: `GIS-C${String(1240 - i).padStart(5, "0")}`, issued_on: day(-i * 3), valid_until: day(365 - i * 3), remarks: null })),
  teaching_assignments: () => rows("sections").flatMap((s) => SUBJECTS.map((_, j) => ({ section_id: s.id, subject_id: j + 1, staff_id: teacherOf(s.id, j + 1) }))),
  rooms: () => [...Array.from({ length: SECTIONS }, (_, i) => ({ name: `Room ${Math.floor(i / 18) + 1}${pad((i % 18) + 1)}`, capacity: 40, branch_id: 1 })), ...["Physics lab", "Chemistry lab", "Computer lab", "Art studio", "Music room", "Main hall"].map((name) => ({ name, capacity: 45, branch_id: 1 }))],
  timetable_slots: () => rows("sections").flatMap((s) => ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"].flatMap((d, di) => [["08:30", "09:15"], ["09:20", "10:05"], ["10:25", "11:10"], ["11:15", "12:00"], ["12:45", "13:30"], ["13:35", "14:20"]].map(([a, b], p) => { const subject = ((p + di + s.id) % 9) + 1; return { section_id: s.id, weekday: d, start_time: `${a}:00`, end_time: `${b}:00`, subject_id: subject, staff_id: teacherOf(s.id, subject), room_id: s.id }; }))),
  assignments: () => { const T = [["Reading journal: chapter 4", 1], ["Fractions and decimals worksheet", 2], ["Plant cell diagram", 3], ["Map work: rivers of India", 4], ["Essay: my favorite season", 5], ["Loops and conditions", 6], ["Still life sketch", 7]] as const; return rows("sections").flatMap((s) => [0, 1].map((k) => { const [name, subject] = T[(s.id + k * 3) % T.length]; return { title: name, section_id: s.id, subject_id: subject, due_at: at(k ? 2 + (s.id % 6) : -(s.id % 5) + 1, 17), max_marks: 20, instructions: "Complete the work in your notebook, then hand in a photo or a typed answer.", file_id: null }; })); },
  submissions: () => rows("assignments").filter((a) => a.id % 2 === 1).flatMap((a) => rows("students").filter((s) => s.section_id === a.section_id && s.id % 7 < 4).slice(0, 8).map((s, i) => ({ assignment_id: a.id, student_id: s.id, answer: "My work is complete. Please see the steps in my notebook.", file_id: null, submitted_at: recent(60 + pick(2800, "su", a.id, s.id)), marks: i % 3 ? 12 + pick(9, "sm", s.id) : null, feedback: i % 3 ? "Clear working. Check your units." : null }))),
  lessons: () => [["Photosynthesis explained", 3], ["Solving linear equations", 2], ["Introduction to Python", 6], ["Reading poetry aloud", 1], ["The water cycle", 3], ["Ancient civilizations", 4], ["Color theory basics", 7], ["Rhythm and tempo", 9]].flatMap(([name, subject], i) => [0, 1, 2].map((k) => ({ title: name, section_id: 7 + i * 6 + k * 2, subject_id: subject, content: "Watch the lesson, make notes, then answer the three questions at the end.", link: "https://greenfield.example/lessons", starts_at: at(k * 2 - 1, 16), file_id: null }))),
  exams: () => [{ name: "Mid-term examination", term_id: 2, start_date: day(-48), end_date: day(-40) }, { name: "Unit test 2", term_id: 2, start_date: day(-14), end_date: day(-9) }, { name: "Final examination", term_id: 2, start_date: day(26), end_date: day(36) }],
  exam_papers: () => rows("exams").flatMap((e) => rows("sections").flatMap((s) => Array.from({ length: PAPER_SUBJECTS }, (_, j) => ({ title: `${e.name} · ${SUBJECTS[j][0]} · Grade ${Math.floor((s.id - 1) / 6) + 1} ${s.name}`, exam_id: e.id, section_id: s.id, subject_id: j + 1, date: day((e.id === 1 ? -48 : e.id === 2 ? -14 : 26) + j), start_time: "09:30:00", max_marks: 100, pass_marks: 35, status: e.id === 1 ? "published" : e.id === 3 ? "draft" : (s.id * 7 + j) % 11 === 0 ? "submitted" : (s.id + j) % 13 === 0 ? "draft" : "approved" })))).reverse(),
  grade_bands: () => [["A+", 90, "Outstanding"], ["A", 80, "Excellent"], ["B", 70, "Very good"], ["C", 60, "Good"], ["D", 45, "Satisfactory"], ["E", 35, "Pass"], ["F", 0, "Needs support"]].map(([grade, min_percent, description]) => ({ grade, min_percent, description })),
  marks: () => rows("exam_papers").filter((p) => p.exam_id === 1).flatMap((p) => inSection(p.section_id).map((s) => ({ paper_id: p.id, student_id: s.id, marks: score(s.id, p.subject_id, 1), absent: false, remark: null }))),
  staff_attendance: () => schoolDays(4).reverse().flatMap((date) => rows("staff").map((s) => { const r = pick(100, "sa", s.id, date); return { staff_id: s.id, date, status: r < 3 ? "leave" : r < 5 ? "absent" : r < 9 ? "late" : "present", note: null }; })),
  leave_requests: () => Array.from({ length: 26 }, (_, i) => ({ staff_id: i === 0 ? 16 : i < 9 ? ME[Object.keys(ME)[i] as keyof typeof ME] : 1 + pick(TEACHERS, "lv", i), kind: from(["casual", "sick", "earned"], "lk", i), start_date: day(i < 6 ? 3 + i * 2 : -i * 3), end_date: day(i < 6 ? 4 + i * 2 : -i * 3 + 1), reason: from(["Family function", "Medical appointment", "Personal work", "Travel"], "lr", i), status: i < 6 ? "pending" : i % 7 === 0 ? "rejected" : "approved", created_at: i < 6 ? at(-1 - (i % 4), 12, i) : at(-i * 3 - 5, 12) })),
  leave_balances: () => rows("staff").flatMap((s) => [["casual", 12], ["sick", 10], ["earned", 15]].map(([kind, days]) => ({ staff_id: s.id, year: base.getFullYear(), kind, days }))),
  salary_structures: () => rows("staff").map((s) => ({ staff_id: s.id, basic: s.id === 127 ? 145000 : 42000 + pick(9, "sal", s.id) * 3000, allowances: 9000 + pick(5, "all", s.id) * 1000, deductions: 3600 })),
  payslips: () => rows("salary_structures").map((s) => ({ staff_id: s.staff_id, month: day(-base.getDate()).slice(0, 7), basic: s.basic, allowances: s.allowances, deductions: s.deductions, unpaid_leave: 0, net: s.basic + s.allowances - s.deductions, status: s.staff_id % 23 === 0 ? "pending" : s.staff_id % 17 === 0 ? "approved" : "paid", paid_on: s.staff_id % 23 && s.staff_id % 17 ? day(-base.getDate()) : null })),
  fee_structures: () => rows("classes").flatMap((c) => ["Term 1", "Term 2"].map((t, i) => ({ name: `${t} tuition, ${c.name}`, class_id: c.id, amount: tuition(c.level), due_date: day(i ? -16 : -110) }))),
  invoices: () => rows("students").flatMap((s) => [2, 1].map((term) => { const level = Math.floor((s.section_id - 1) / 6) + 1, amount = tuition(level), r = pick(100, "inv", s.id), discount = pick(20, "disc", s.id) === 0 ? 1500 : 0, due = amount - discount;
    const paid = term === 1 || r >= 21 || CHILDREN[1] === s.id ? due : r >= 14 ? Math.round(due / 2) : 0; return { student_id: s.id, fee_structure_id: (level - 1) * 2 + term, title: `Term ${term} tuition`, amount, discount, paid: CHILDREN[0] === s.id && term === 2 ? 0 : paid, due_date: day(term === 2 ? (r < 5 ? 9 : -20 + pick(9, "dd", s.id)) : -110) }; })).map((r) => ({ ...r, status: r.paid === 0 ? "unpaid" : r.paid < r.amount - r.discount ? "part paid" : "paid" })),
  payments: () => rows("invoices").filter((i) => i.paid > 0).map((i) => { const ago = i.title.startsWith("Term 2") ? pick(88, "pay", i.id) : 92 + pick(88, "pay", i.id); return { invoice_id: i.id, student_id: i.student_id, amount: i.paid, method: from(["upi", "upi", "card", "bank transfer", "online", "cash", "cheque"], "pm", i.id), reference: `TXN${100000 + pick(899999, "ref", i.id)}`, status: "received", paid_at: ago === 0 ? recent(15 + pick(400, "pt", i.id)) : at(-ago, 9 + pick(8, "ph", i.id), pick(60, "pn", i.id)), reconciled: ago > 4 }; }).sort((a, b) => (a.paid_at < b.paid_at ? 1 : -1)).map((p, i, all) => ({ receipt_no: `GIS-R${String(all.length - i).padStart(6, "0")}`, ...p })),
  ledger_entries: () => Array.from({ length: 7 }, (_, m) => m).flatMap((m) => [...income.map((x) => ["income", ...x] as const), ...expense.map((x) => ["expense", ...x] as const)].map(([kind, category, amount, d]) => ({ kind, category, description: `${category} for ${new Date(base.getFullYear(), base.getMonth() - m, 1).toLocaleDateString("en-GB", { month: "long" })}`, amount: Math.round((amount * (92 + pick(17, category, m))) / 100 / 100) * 100, date: iso(new Date(base.getFullYear(), base.getMonth() - m, d)), reference: `V${2400 - m * 9 + d}`, reconciled: m > 0 }))).filter((e) => e.date <= TODAY).sort((a, b) => (a.date < b.date ? 1 : -1)),
  books: () => BOOKS.map(([name, author, category], i) => ({ title: name, author, isbn: `978-0-00-${String(100000 + pick(899999, "isbn", i))}-${i % 10}`, category, shelf: `${"ABCDEF"[i % 6]}${1 + (i % 9)}`, copies: 6 + pick(24, "cop", i) })),
  loans: () => Array.from({ length: 140 }, (_, i) => { const ago = 1 + Math.floor(i / 3), back = i > 24 && i % 4 !== 0 ? Math.max(1, ago - 4 - pick(9, "bk", i)) : null, late = back === null ? 0 : Math.max(0, ago - 14 - back); return { book_id: 1 + pick(BOOKS.length, "lb", i), student_id: i === 3 ? CHILDREN[0] : 1 + pick(STUDENTS, "ls", i), staff_id: null, loaned_on: day(-ago), due_on: day(14 - ago), returned_on: back === null ? null : day(-back), fine: late * 5, fine_paid: late > 0 && i % 2 === 0 }; }),
  vehicles: () => ROUTES.map((_, i) => ({ registration_no: `GF 01 B ${2101 + i * 37}`, model: from(["Tata Starbus 40", "Ashok Leyland Sunshine", "Eicher Skyline 35"], "vm", i), capacity: i % 3 === 2 ? 35 : 40 })),
  drivers: () => ROUTES.map((_, i) => ({ name: `${from(BOYS, "drf", i)} ${from(LAST, "drl", i)}`, phone: phone("dr", i), license_no: `DL${80210 + i * 113}`, license_expires_on: day(i === 4 ? 21 : i === 9 ? 47 : 200 + i * 60) })),
  routes: () => ROUTES.map((name, i) => ({ name: `Route ${i + 1}, ${name}`, vehicle_id: i + 1, driver_id: i + 1, stops: `${name}\n${STREETS[i % 8]}\n${STREETS[(i + 3) % 8]}\nSchool gate` })),
  route_students: () => rows("students").filter((s) => s.id % 6 === 0 || s.id === CHILDREN[0]).map((s) => ({ route_id: 1 + pick(ROUTES.length, "ro", s.id), student_id: s.id, stop: from(STREETS, "sp", s.id) })),
  vehicle_positions: () => ROUTES.map((_, i) => ({ vehicle_id: i + 1, latitude: 23.0225 + (pick(90, "la", i) - 45) / 1000, longitude: 72.5714 + (pick(90, "lo", i) - 45) / 1000, speed_kmh: i % 4 === 3 ? 0 : 18 + pick(24, "sp", i), recorded_at: recent(1 + (i % 5)) })),
  hostels: () => [{ name: "Ganga House", kind: "girls", warden_id: 134, address: "East wing, main campus" }, { name: "Himalaya House", kind: "boys", warden_id: 134, address: "West wing, main campus" }],
  hostel_rooms: () => [1, 2].flatMap((h) => Array.from({ length: 24 }, (_, i) => ({ hostel_id: h, name: `${h === 1 ? "G" : "H"}-${101 + Math.floor(i / 12) * 100 + (i % 12)}`, beds: 4 }))),
  hostel_allocations: () => { const girls = rows("students").filter((s) => s.gender === "female" && s.id % 11 === 0).slice(0, 84), boys = rows("students").filter((s) => s.gender === "male" && s.id % 11 === 0).slice(0, 88); return [...girls.map((s, i) => ({ room_id: Math.floor(i / 4) + 1, student_id: s.id })), ...boys.map((s, i) => ({ room_id: 25 + Math.floor(i / 4), student_id: s.id }))].map((r) => ({ ...r, start_date: day(-90 - pick(90, "ha", r.student_id)), end_date: null })); },
  hostel_attendance: () => rows("hostel_allocations").map((a) => ({ student_id: a.student_id, date: day(-1), status: a.id % 29 === 0 ? "excused" : "present", note: null })),
  items: () => ([["A4 paper", "Stationery", "ream", 184, 60], ["Whiteboard markers", "Stationery", "box", 22, 30], ["Exercise books", "Stationery", "pack", 640, 200], ["Printer toner", "Technology", "unit", 4, 6], ["Lab beakers, 250 ml", "Science", "unit", 96, 40], ["Safety goggles", "Science", "unit", 70, 50], ["Footballs", "Sports", "unit", 28, 12], ["Badminton rackets", "Sports", "unit", 34, 16], ["First aid kits", "Health", "unit", 9, 10], ["Hand sanitizer, 5 L", "Health", "can", 31, 12], ["Paint sets", "Art", "set", 58, 25], ["Classroom chairs", "Furniture", "unit", 112, 40]] as const).map(([name, category, unit, quantity, reorder_level]) => ({ name, category, unit, location: "Main store", quantity, reorder_level })),
  stock_movements: () => Array.from({ length: 30 }, (_, i) => ({ item_id: 1 + pick(12, "it", i), change: i % 4 === 0 ? 40 : -(2 + pick(14, "ch", i)), reason: i % 4 === 0 ? "New delivery" : from(["Issued to classes", "Issued to labs", "Sports day"], "re", i), date: day(-i * 2) })),
  assets: () => ([["Projector, Epson EB-X51", "good", 48500], ["Smart board, 75 inch", "good", 142000], ["Upright piano", "needs repair", 215000], ["Science lab oven", "in repair", 63500], ["Library server", "good", 128000], ["Diesel generator, 62 kVA", "good", 685000], ["Desktop computer set", "good", 52400], ["Water cooler", "good", 38900], ["Photocopier", "needs repair", 174000], ["Public address system", "good", 91500]] as const).map(([name, condition, cost], i) => ({ name, tag: `GIS-A${1001 + i}`, location: from(["Main building", "Science block", "Library", "Main hall"], "as", i), assigned_to: from(["IT team", "Science department", "Administration"], "at", i), condition, purchased_on: day(-200 - i * 130), cost })),
  visitors: () => Array.from({ length: 34 }, (_, i) => { const mins = i < 7 ? 25 + i * 38 : 0, came = mins ? recent(mins) : at(-1 - Math.floor((i - 7) / 5), 9 + (i % 6), i); return { name: `${from(i % 2 ? GIRLS : BOYS, "vf", i)} ${from(LAST, "vl", i)}`, phone: phone("v", i), host: from(["Eleanor Hughes", "Anita Desai", "Vikram Shah", "Priya Nair", "Leela Thomas"], "vh", i), purpose: from(["Parent meeting", "Admission inquiry", "Delivery", "Maintenance", "Document collection"], "vp", i), badge_no: `V${220 - i}`, arrived_at: came, departed_at: i < 3 ? null : new Date(new Date(came).getTime() + (12 + pick(20, "vd", i)) * 60_000).toISOString() }; }),
  notifications: () => ([["Term 2 fee reminder", "The due date for Term 2 tuition has passed. Please clear any balance or contact the accounts office.", "parents", 412], ["Staff meeting on Thursday", "We meet in the main hall at 3:00 PM to review the final exam plan.", "staff", 138], ["Sports day practice", "Practice starts at 7:30 AM all week. Students should bring water and a cap.", "students", 2458], ["Bus route 4 timing", "Route 4 will leave ten minutes earlier from Monday.", "parents", 74]] as const).map(([name, body, audience, sent], i) => ({ title: name, body, channel: "in_app", audience, sent, failed: 0, created_at: at(-1 - i * 3, 10) })),
  announcements: () => ([["Annual sports day", "All houses take part. Families are welcome from 8:30 AM at the main ground.", "everyone", -1], ["Science exhibition entries open", "Grades 6 to 12 can register projects with their science teacher until Friday.", "students", -2], ["Winter uniform", "Students may wear the winter uniform from this week.", "everyone", -4], ["Final exam syllabus published", "Subject teachers have shared the syllabus with each section.", "everyone", -6], ["Library week", "Borrow up to four books during library week.", "students", -9]] as const).map(([name, body, audience, d]) => ({ title: name, body, audience, publish_on: day(d), created_at: at(d, 9) })),
  events: () => ([["Parent-teacher meeting", 2, 9, "Main hall", "Meet your child's teachers between 9:00 AM and 1:00 PM."], ["Inter-house debate", 4, 11, "Auditorium", null], ["Annual sports day", 6, 8, "Main ground", "Track events, team games and the march past."], ["Science exhibition", 11, 10, "Science block", null], ["Staff training day", 15, 9, "Library", null], ["Art and craft fair", 19, 10, "Courtyard", null], ["Final examination begins", 26, 9, null, null], ["Music recital", -3, 16, "Auditorium", null], ["Career guidance session", -8, 11, "Library", null], ["Health check-up camp", -12, 9, "Clinic", null], ["Book fair", 0, 10, "Library", "Open to all students until 3:00 PM."]] as const).map(([name, d, h, location, description]) => ({ title: name, starts_at: at(d, h), ends_at: at(d, h + 3), location, description, audience: "everyone" })),
  audit_logs: () => Array.from({ length: 160 }, (_, i) => { const id = i % 3 ? 1 + pick(138, "au", i) : [129, 130, 127, 131][i % 4], u = rows("users")[id - 1], [action, entity] = i % 3 ? ["sign-in", null] : from([["create", "payments"], ["update", "students"], ["approve", "leave_requests"], ["create", "visitors"], ["export", "invoices"]] as const, "ac", i); return { user_id: u.id, username: u.username, action, entity, entity_id: entity ? 1 + pick(900, "ae", i) : null, changes: null, ip: `10.0.${pick(8, "i1", i)}.${2 + pick(240, "i2", i)}`, created_at: recent(4 + i * 47) }; }),
};

export function rows(key: string): Row[] {
  let found = cache.get(key);
  if (!found) { found = make(build[key]?.() ?? []); cache.set(key, found); }
  return found;
}
export const replace = (key: string, next: Row[]) => void cache.set(key, next);
let groups: { of: Row[]; map: Map<number, Row[]> } | null = null;
/** Active students of one section. */
export function inSection(id: number): Row[] {
  const all = rows("students");
  if (groups?.of !== all) { const map = new Map<number, Row[]>(); for (const s of all) if (s.status === "active") map.set(s.section_id, [...(map.get(s.section_id) ?? []), s]); groups = { of: all, map }; }
  return groups.map.get(id) ?? [];
}
const NAME: Record<string, (r: Row) => string> = {
  sections: (r) => `${label("classes", r.class_id)} ${r.name}`, students: (r) => `${r.full_name} (${r.admission_no})`, staff: (r) => `${r.full_name} (${r.employee_no})`, users: (r) => `${r.full_name} (${r.username})`,
  vehicles: (r) => r.registration_no, books: (r) => r.title, assignments: (r) => r.title, exam_papers: (r) => r.title, invoices: (r) => r.title,
};
export const byId = (key: string, id: number) => { const all = rows(key), quick = all[id - 1]; return quick?.id === id ? quick : all.find((r) => r.id === id); };
export function label(key: string, id: number | null): string { const r = id ? byId(key, id) : undefined; return r ? NAME[key]?.(r) ?? r.name ?? `#${id}` : ""; }
