/** The inbox. */
let inbox = [
  { id: 1, title: "Staff meeting on Thursday", body: "We meet in the main hall at 3:00 PM to review the final exam plan.", at: new Date(Date.now() - 42 * 60_000).toISOString(), read: false, for: "staff" },
  { id: 2, title: "Bus route 4 timing", body: "Route 4 will leave ten minutes earlier from Monday.", at: new Date(Date.now() - 5 * 3600_000).toISOString(), read: false, for: "all" },
  { id: 3, title: "Final exam syllabus", body: "The syllabus is ready. Subject teachers have shared it with each section.", at: new Date(Date.now() - 30 * 3600_000).toISOString(), read: true, for: "all" },
];

export const markInboxRead = () => { inbox = inbox.map((i) => ({ ...i, read: true })); };
export const messages = (role: string) => inbox.filter((i) => i.for === "all" || !["parent", "student"].includes(role)).map(({ for: _, ...i }) => i);
