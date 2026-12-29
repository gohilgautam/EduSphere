/** What the server sends about quizzes. */
export type Q = { id: number; question: string; kind: string; marks: number; topic: string | null; difficulty: string; options: Record<string, string>; answer?: string | null; chosen?: string | null };
export type Attempt = { id: number; title: string; seconds_left: number; answers: Record<string, string>; questions: Q[] };
