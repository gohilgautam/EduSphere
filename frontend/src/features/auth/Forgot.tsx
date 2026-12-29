/** Asking for a link to set a new password. */
import { api } from "@/api";
import { OneForm } from "./Frame";

export const Forgot = () => <OneForm heading="Reset your password" about="We'll email you a link that works once." submit="Send reset link" send={(v) => api.post("/auth/forgot", v)} fields={[{ name: "login", label: "Username or email", type: "string", required: true }]} />;
