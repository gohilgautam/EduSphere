/** Everyone's score in one quiz. */
import type { Row } from "@/api";
import { Name } from "@/app/bits";
import { Load, Records, Status } from "@/app/kit";

export const QuizScores = ({ id }: { id: number }) => <Load<Row[]> path={`/quizzes/${id}/results`}>{(rows) => <Records rows={rows} keyOf={(r) => r.id} columns={[{ label: "Student", cell: (r) => <Name>{r.name}</Name> }, { label: "Number", cell: (r) => r.number },
  { label: "Status", cell: (r) => <Status value={r.state === "done" ? "approved" : "pending"}>{r.state === "done" ? "Done" : r.state === "started" ? "Started" : "Not taken"}</Status> }, { label: "Marks", num: true, cell: (r) => r.score === null ? "–" : `${r.score} / ${r.out_of}` }]} />}</Load>;
