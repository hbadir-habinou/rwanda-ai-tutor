// Service worker : met en cache la COQUILLE de l'application, jamais les
// reponses du tuteur.
//
// Deux raisons de ne pas cacher /ask. D'abord une reponse mise en cache
// perdrait son ancrage : l'index peut changer, la citation ne serait plus
// verifiable. Ensuite le projet affirme qu'une reponse vient toujours du
// manuel courant - servir une vieille reponse sans le dire contredirait
// exactement ce que ce systeme existe pour garantir.
//
// Hors ligne, l'application se charge et dit qu'elle ne peut pas repondre.
// C'est la position du memo : le hors ligne livre du contenu, pas de la
// generation. Voir docs/08_recommendation_memo.md.

const CACHE = 'tutor-shell-v1';
const SHELL = [
  '/',
  '/index.html',
  '/manifest.json',
  '/icon-192.png',
  '/icon-512.png',
  '/static-i18n/en.json',
  '/static-i18n/fr.json',
  '/static-i18n/rw.json',
];

self.addEventListener('install', e => {
  e.waitUntil(
    caches.open(CACHE)
      // addAll echoue en bloc si un seul fichier manque : on tolere l'absence.
      .then(c => Promise.allSettled(SHELL.map(u => c.add(u))))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener('activate', e => {
  e.waitUntil(
    caches.keys()
      .then(ks => Promise.all(ks.filter(k => k !== CACHE).map(k => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', e => {
  const url = new URL(e.request.url);
  if (e.request.method !== 'GET' || url.origin !== self.location.origin) return;
  // /ask et /health passent toujours par le reseau, jamais par le cache.
  if (url.pathname === '/ask' || url.pathname === '/health') return;

  e.respondWith(
    caches.match(e.request).then(hit => {
      const net = fetch(e.request).then(res => {
        if (res && res.ok) {
          const copy = res.clone();
          caches.open(CACHE).then(c => c.put(e.request, copy));
        }
        return res;
      }).catch(() => hit);
      // Le cache repond tout de suite, le reseau rafraichit derriere.
      return hit || net;
    })
  );
});
