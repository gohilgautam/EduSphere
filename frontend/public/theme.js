// Runs before the page draws, so dark mode doesn't flash white.
try {
  var t = localStorage.getItem("theme") || "system";
  var dark = t === "dark" || (t === "system" && matchMedia("(prefers-color-scheme: dark)").matches);
  document.documentElement.classList.toggle("dark", dark);
} catch (e) {}
