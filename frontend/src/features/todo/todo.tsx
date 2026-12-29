/** What is waiting for a teacher, parent or student. */
import { useQuery } from "@tanstack/react-query";
import { ListChecks } from "lucide-react";
import { Link } from "react-router-dom";
import { api } from "@/api";
import { Line, Load, None, Panel, Rows } from "@/app/kit";
import { title, useMeta } from "@/lib/core";

export type Todo = { module: string; count: number; text: string; tab: string | null };
export const TODO_ROLES = ["teacher", "parent", "student"];
export const todoLink = (x: Todo) => `/m/${x.module}${x.tab ? `?tab=${x.tab}` : ""}`;

export const Waiting = () => <Panel heading="Waiting for you"><Load<Todo[]> path="/todo" rows={2}>{(items) => !items.length ? <None>You're up to date.</None> : <Rows>{items.map((x) => (
  <Line key={x.text} icon={ListChecks} main={<Link to={todoLink(x)} className="hover:underline">{title(x.text)}</Link>}><b className="tabular-nums">{x.count}</b></Line>))}</Rows>}</Load></Panel>;

export const useTodo = () => { const { user } = useMeta(); return useQuery({ queryKey: ["/todo"], queryFn: () => api.get<Todo[]>("/todo"), enabled: TODO_ROLES.includes(user.role) }).data ?? []; };
