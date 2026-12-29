/** The librarian's dashboard. */
import { AlertTriangle, BookOpen, LibraryBig, Wallet } from "lucide-react";
import { Bars } from "@/app/charts";
import { Grid, Line, More, None, Panel, Rows, Stats, Status } from "@/app/kit";
import { showDay, useAllRows, useMeta, useMoney } from "@/lib/core";
import { Page, Welcome } from "./layout";
import { Upcoming } from "./lists";

export function Librarian() {
  const { today } = useMeta();
  const money = useMoney();
  const books = useAllRows("books"), loans = useAllRows("loans");
  const out = loans.items.filter((l) => !l.returned_on), late = out.filter((l) => l.due_on < today);
  const groups = Object.entries(books.items.reduce<Record<string, number>>((t, b) => ({ ...t, [b.category || "No category"]: (t[b.category || "No category"] ?? 0) + b.copies }), {})).sort((a, b) => b[1] - a[1]);
  const top = groups.slice(0, 6), rest = groups.slice(6).reduce((t, g) => t + g[1], 0);
  return <Page><Welcome about="Loans, returns and the catalog." quick={[{ to: "/m/library?tab=loans&new=1", label: "Lend a book", icon: BookOpen, module: "library", action: "create" }, { to: "/m/library?tab=books&new=1", label: "Add book", icon: LibraryBig, module: "library", action: "create" }]} />
    <Stats loading={loans.loading || books.loading} items={[{ label: "Titles", value: books.total, icon: LibraryBig, to: "/m/library?tab=books" }, { label: "On loan", value: out.length, icon: BookOpen, to: "/m/library?tab=loans" }, { label: "Overdue", value: late.length, icon: AlertTriangle }, { label: "Unpaid fines", value: loans.items.filter((l) => !l.fine_paid).reduce((t, l) => t + l.fine, 0), format: (v) => money(v), icon: Wallet }]} />
    <Grid><Panel heading="Overdue books" action={<More to="/m/library?tab=loans" />}>{late.length ? <Rows>{late.slice(0, 6).map((l) => <Line key={l.id} icon={BookOpen} main={l._labels?.book_id} sub={l._labels?.student_id ?? l._labels?.staff_id}><Status value="overdue">Due {showDay(l.due_on)}</Status></Line>)}</Rows> : <None>No books are overdue.</None>}</Panel>
      <Bars heading="Copies by category" x="category" loading={books.loading} data={[...top, ...(rest ? [["Other", rest] as [string, number]] : [])].map(([category, copies]) => ({ category, copies }))} series={[{ key: "copies", name: "Copies", color: "var(--chart-1)" }]} /><Upcoming /></Grid></Page>;
}
