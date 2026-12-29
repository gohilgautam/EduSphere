/** Setting a new password from a link. */
import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "@/api";
import { OneForm } from "./Frame";
import { password } from "./fields";

export function Reset() {
  const [token] = useState(() => location.hash.slice(1));
  const go = useNavigate();
  return <OneForm heading="Choose a new password" submit="Change password" fields={[password]} send={async (v) => { const r = await api.post("/auth/reset", { ...v, token }); go("/reset", { replace: true }); return r; }} />;
}
