// Service worker PULIH: menyimpan Halaman Posko di HP supaya tetap bisa dibuka saat internet putus.
// Strategi: coba internet dulu (network-first). Kalau gagal atau terlalu lama, pakai salinan terakhir.

const CACHE = "pulih-v1";
const KERANGKA = ["/posko", "/static/css/pulih.css", "/static/js/app.js", "/static/icons/pulih.svg", "/manifest.webmanifest"];
const BATAS_TUNGGU_MS = 4000;

self.addEventListener("install", (event) => {
  event.waitUntil(caches.open(CACHE).then((cache) => cache.addAll(KERANGKA)));
  self.skipWaiting();
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys().then((kunci) => Promise.all(kunci.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
  );
  self.clients.claim();
});

function denganBatasWaktu(promise, ms) {
  return new Promise((resolve, reject) => {
    const timer = setTimeout(() => reject(new Error("timeout")), ms);
    promise.then(
      (hasil) => { clearTimeout(timer); resolve(hasil); },
      (err) => { clearTimeout(timer); reject(err); }
    );
  });
}

self.addEventListener("fetch", (event) => {
  const req = event.request;
  if (req.method !== "GET" || new URL(req.url).origin !== self.location.origin) return;

  event.respondWith(
    denganBatasWaktu(fetch(req), BATAS_TUNGGU_MS)
      .then((resp) => {
        if (resp.ok) {
          const salinan = resp.clone();
          caches.open(CACHE).then((cache) => cache.put(req, salinan));
        }
        return resp;
      })
      .catch(async () => {
        const tersimpan = await caches.match(req, { ignoreSearch: true });
        if (tersimpan) return tersimpan;
        if (req.mode === "navigate") return caches.match("/posko");
        return Response.error();
      })
  );
});
