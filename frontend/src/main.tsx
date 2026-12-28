import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter } from "react-router-dom";
import { Toaster } from "sonner";
import { ApiError } from "@/api";
import App from "@/App";
import { TooltipProvider } from "@/components/ui/tooltip";
import { PrefsProvider, usePrefs } from "@/lib/prefs";
import "./index.css";

const client = new QueryClient({ defaultOptions: { queries: { staleTime: 15_000, refetchOnWindowFocus: false, retry: (count, e) => count < 2 && (!(e instanceof ApiError) || e.status === 0 || e.status >= 500) } } });
const Toasts = () => <Toaster theme={usePrefs().dark ? "dark" : "light"} richColors closeButton position="bottom-right" style={{ fontFamily: "inherit" }} />;

createRoot(document.getElementById("root")!).render(
  <StrictMode><QueryClientProvider client={client}><PrefsProvider><TooltipProvider delayDuration={100}><BrowserRouter><App /></BrowserRouter></TooltipProvider><Toasts /></PrefsProvider></QueryClientProvider></StrictMode>,
);
