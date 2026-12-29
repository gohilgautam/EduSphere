/** Printed certificates, payslips and receipts. */
import { useParams } from "react-router-dom";
import { Load } from "@/app/kit";
import { Bar, Head, Pairs, Paper } from "./Paper";

export function PrintPage() {
  const { kind, id } = useParams();
  return <><Bar /><Load<any> path={`/print/${kind}/${id}`}>{(d) => <Paper card={d.layout === "card"}><Head name={d.school.name} about={[d.school.motto, d.school.address].filter(Boolean).join(" · ")} logo={d.school.logo_url} />
    <h1 className="text-2xl font-bold">{d.title}</h1>{d.number && <p className="text-slate-600">No. {d.number}</p>}{d.body && <p className="my-6 text-lg leading-relaxed">{d.body}</p>}<Pairs items={d.fields} />
    {kind === "certificates" && <footer className="mt-20 ml-auto w-52 border-t border-slate-900 pt-1 text-center text-sm">Authorised signature</footer>}</Paper>}</Load></>;
}
