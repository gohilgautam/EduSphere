/** Charts that count records by status. */
import { useQueries } from "@tanstack/react-query";
import { api, query } from "@/api";
import { Donut, type Slice } from "@/app/charts";
import { useListInfo } from "@/lib/core";

/** How many records a list has for each value of one field. */
export function useCounts(key: string, field: string, values: string[]) {
  const allowed = !!useListInfo(key);
  const r = useQueries({ queries: values.map((v) => { const path = `/r/${key}${query({ [field]: v, size: 1 })}`; return { queryKey: ["list", key, path], queryFn: () => api.get<{ total: number }>(path), enabled: allowed }; }) });
  return { allowed, loading: allowed && r.some((x) => x.isPending), counts: r.map((x) => x.data?.total ?? 0) };
}

export const TONE = { good: "var(--good)", warn: "var(--chart-3)", bad: "var(--bad)", a: "var(--chart-1)", b: "var(--chart-1)", c: "var(--chart-4)", idle: "var(--muted-foreground)" };

export function CountDonut({ heading, list, field, slices, center }: { heading: string; list: string; field: string; slices: [string, string, string][]; center: string }) {
  const { allowed, loading, counts } = useCounts(list, field, slices.map((s) => s[0]));
  return allowed ? <Donut heading={heading} center={center} loading={loading} data={slices.map(([, name, color], i): Slice => ({ name, color, value: counts[i] }))} /> : null;
}

export const InvoiceDonut = () => <CountDonut heading="Invoices" center="Invoices" list="invoices" field="status" slices={[["paid", "Paid", TONE.good], ["part paid", "Part paid", TONE.a], ["unpaid", "Unpaid", TONE.warn]]} />;
export const PapersDonut = () => <CountDonut heading="Exam papers" center="Papers" list="exam_papers" field="status" slices={[["draft", "Marks not in", TONE.idle], ["submitted", "Waiting for approval", TONE.warn], ["approved", "Approved", TONE.b], ["published", "Published", TONE.good]]} />;
