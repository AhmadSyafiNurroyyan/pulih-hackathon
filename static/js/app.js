// Daftarkan service worker dan tampilkan pita offline saat internet putus.
if ("serviceWorker" in navigator) {
  navigator.serviceWorker.register("/sw.js").catch(() => {});
}

function perbaruiStatusJaringan() {
  const offline = !navigator.onLine;
  const pita = document.getElementById("pita-offline");
  const indikator = document.getElementById("indikator-data");
  if (pita) pita.hidden = !offline;
  if (indikator) {
    indikator.textContent = offline ? "Offline" : "Online";
    indikator.classList.toggle("indikator--offline", offline);
  }
}

window.addEventListener("online", perbaruiStatusJaringan);
window.addEventListener("offline", perbaruiStatusJaringan);
perbaruiStatusJaringan();
