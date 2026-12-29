/** Who has answered a consent form. */
import type { Row } from "@/api";
import { Name } from "@/app/bits";
import { Load, Records, Status } from "@/app/kit";
import { title } from "@/lib/core";

export function FormReplies({ id }: { id: number }) {
  return <Load<Row[]> path={`/consent/${id}/replies`}>{(rows) => { const count = (a: string | null) => rows.filter((r) => r.answer === a).length;
    return <><div className="mb-4 flex flex-wrap gap-2"><Status value="approved">{`${count("agreed")} agreed`}</Status><Status value="rejected">{`${count("declined")} declined`}</Status><Status value="pending">{`${count(null)} not answered`}</Status></div>
      <Records rows={rows} keyOf={(r) => r.id} columns={[{ label: "Student", cell: (r) => <Name>{r.name}</Name> }, { label: "Answer", cell: (r) => r.answer ? <Status value={r.answer === "agreed" ? "approved" : "rejected"}>{title(r.answer)}</Status> : <Status value="pending">Not answered</Status> }, { label: "Signed by", cell: (r) => <span translate="no">{r.signed_name ?? "–"}</span> }]} /></>; }}</Load>;
}
