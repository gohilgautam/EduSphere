/** Cover lessons and syllabus progress. */
import type { Row } from "@/api";
import { byId, day, label, rows, weekday } from "@/demo/data";
import { dress, scope } from "./records";

export const covers = new Map<string, number>();

export function cover(date: string) {
  const away = new Set([...rows("staff_attendance").filter((a) => a.date === date && ["absent", "leave"].includes(a.status)).map((a) => a.staff_id), ...rows("leave_requests").filter((l) => l.status === "approved" && l.start_date <= date && l.end_date >= date).map((l) => l.staff_id)]);
  const today = rows("timetable_slots").filter((s) => s.weekday === weekday(date));
  return today.filter((s) => away.has(s.staff_id)).sort((a, b) => a.start_time.localeCompare(b.start_time)).slice(0, 20).map((s) => {
    const busy = new Set(today.filter((x) => x.start_time === s.start_time).map((x) => covers.get(`${x.id}${date}`) ?? x.staff_id)), chosen = covers.get(`${s.id}${date}`) ?? null;
    return { ...dress("timetable_slots")(s), cover_id: chosen, cover: chosen && byId("staff", chosen)!.full_name, free: rows("staff").slice(0, 126).filter((x) => !away.has(x.id) && (!busy.has(x.id) || x.id === chosen)).slice(0, 25).map((x) => ({ id: x.id, name: x.full_name })) }; });
}

export function syllabus(role: string) {
  const groups = new Map<string, Row[]>();
  for (const p of scope(role, "lesson_plans")) { const k = `${p.section_id}-${p.subject_id}`; groups.set(k, [...(groups.get(k) ?? []), p]); }
  return [...groups.values()].map((g) => ({ section: label("sections", g[0].section_id), subject: label("subjects", g[0].subject_id), planned: g.length, completed: g.filter((p) => p.status === "completed").length, behind: g.filter((p) => p.status !== "completed" && p.week_start < day(-7)).length }));
}
