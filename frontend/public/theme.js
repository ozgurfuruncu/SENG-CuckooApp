// Apply the preference before CSS paints. Storage can be unavailable in private browsing.
(() => {
  let theme;
  try { theme = localStorage.getItem("cuckoo.theme"); } catch {}
  document.documentElement.dataset.theme = theme === "light" || theme === "dark" ? theme : "system";
})();
