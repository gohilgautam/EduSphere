/** Asking for a link to set a new password. */
import { api } from "@/api";
import { OneForm } from "./Frame";

export const Forgot = () => <OneForm heading="Reset your password" about="Enter the email address on your account." submit="Send reset link" send={(v) => api.post("/auth/forgot", v)} fields={[{ name: "email", label: "Email", type: "email", required: true }]} />;
