// Gerado por loja/construir_web.py. Guarda a app no telemóvel; os dados (tempo, culturas...) guarda-os a própria app.
const CACHE = 'almanact-2d041ed3c916';
// cada browser só usa um dos dois motores de desenho
const chrome = /Chrome\//.test(navigator.userAgent);
const LISTA = ["assets/AssetManifest.bin", "assets/AssetManifest.bin.json", "assets/AssetManifest.json", "assets/FontManifest.json", "assets/assets/icone/icone.png", "assets/fonts/MaterialIcons-Regular.otf", "assets/fonts/Roboto-Bold.ttf", "assets/fonts/Roboto-Medium.ttf", "assets/fonts/Roboto-Regular.ttf", "assets/packages/cupertino_icons/assets/CupertinoIcons.ttf", "assets/shaders/ink_sparkle.frag", "canvaskit/canvaskit.js", "canvaskit/canvaskit.wasm", "canvaskit/chromium/canvaskit.js", "canvaskit/chromium/canvaskit.wasm", "favicon.png", "flutter.js", "flutter_bootstrap.js", "icons/Icon-192.png", "icons/Icon-512.png", "icons/Icon-maskable-192.png", "icons/Icon-maskable-512.png", "index.html", "main.dart.js", "manifest.json"].filter((f) => !f.startsWith('canvaskit/') || f.startsWith('canvaskit/chromium/') === chrome);
const RAIZ = new URL('./', self.location).href;

self.addEventListener('install', (e) => {
  self.skipWaiting();
  e.waitUntil(caches.open(CACHE).then((c) => c.addAll(LISTA.map((f) => new Request(RAIZ + encodeURI(f), { cache: 'reload' })))));
});

self.addEventListener('activate', (e) => {
  e.waitUntil(
    caches.keys()
      .then((ks) => Promise.all(ks.filter((k) => k.startsWith('almanact-') && k !== CACHE).map((k) => caches.delete(k))))
      .then(() => self.clients.claim()),
  );
});

self.addEventListener('fetch', (e) => {
  if (e.request.method !== 'GET' || !e.request.url.startsWith(RAIZ)) return;
  const pedido = e.request.mode === 'navigate' ? RAIZ + 'index.html' : e.request.url.split(/[?#]/)[0];
  e.respondWith(caches.open(CACHE).then((c) => c.match(pedido)).then((r) => r || fetch(e.request)));
});
