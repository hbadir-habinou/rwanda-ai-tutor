// Service worker : met en cache la COQUILLE de l'application, jamais les
// reponses du tuteur, jamais les routes qui dependent de qui est connecte.
//
// Deux raisons de ne pas cacher /ask. D'abord une reponse mise en cache
// perdrait son ancrage : l'index peut changer, la citation ne serait plus
// verifiable. Ensuite le projet affirme qu'une reponse vient toujours du
// manuel courant - servir une vieille reponse sans le dire contredirait
// exactement ce que ce systeme existe pour garantir.
//
// /me est exclu pour une autre raison : la reponse depend de l'en-tete
// Authorization, mais la cle du cache est l'URL seule. Sur un appareil
// partage - le cas normal dans une salle de classe - un eleve recevrait le
// /me de l'enseignant precedent, donc ses passages sources.
//
// Les chaines de langue et index.html passent par le reseau d'abord, avec un
// repli sur le cache au bout de 2,5 s. Sans cela, apres un deploiement, le
// premier chargement sert encore l'ancienne version et une cle de traduction
// ajoutee reste invisible une visite de plus.
//
// Hors ligne, l'application se charge et dit qu'elle ne peut pas repondre.
// C'est la position du memo : le hors ligne livre du contenu, pas de la
// generation. Voir docs/08_recommendation_memo.md.

const CACHE = 'tutor-shell-v3';
const DELAI_RESEAU = 2500;

// Reseau d'abord : doit etre a jour des qu'il y a du reseau.
const FRAIS = ['/', '/index.html', '/firebase-config.js'];
// Cache d'abord : ne change qu'entre deux versions de l'application.
const STABLE = ['/manifest.json', '/manifest.fr.json', '/manifest.rw.json',
    '/icon-192.png', '/icon-512.png', '/apple-touch-icon.png'
];
const estLangue = p => p.startsWith('/static-i18n/');

const SHELL = FRAIS.concat(STABLE, ['/static-i18n/en.json',
    '/static-i18n/fr.json', '/static-i18n/rw.json'
]);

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

// Abandonne l'attente au bout de ms, sans annuler la requete : elle continue
// en arriere-plan et rafraichit le cache pour la prochaine fois.
function avecDelai(p, ms) {
    return new Promise((ok, non) => {
        const id = setTimeout(() => non(new Error('delai depasse')), ms);
        p.then(r => {
            clearTimeout(id);
            ok(r);
        }, e => {
            clearTimeout(id);
            non(e);
        });
    });
}

async function reseauDabord(req) {
    const cache = await caches.open(CACHE);
    const reseau = fetch(req).then(res => {
        if (res && res.ok) cache.put(req, res.clone());
        return res;
    });
    reseau.catch(() => {}); // sinon rejet non traite quand on sert le cache
    try {
        return await avecDelai(reseau, DELAI_RESEAU);
    } catch {
        const hit = await cache.match(req) ||
            (req.mode === 'navigate' ? await cache.match('/index.html') : null);
        return hit || reseau;
    }
}

async function cacheDabord(req) {
    const cache = await caches.open(CACHE);
    const hit = await cache.match(req);
    if (hit) return hit;
    const res = await fetch(req);
    if (res && res.ok) cache.put(req, res.clone());
    return res;
}

self.addEventListener('fetch', e => {
    const req = e.request;
    if (req.method !== 'GET') return;
    const url = new URL(req.url);
    if (url.origin !== self.location.origin) return;
    const p = url.pathname;

    if (req.mode === 'navigate' || FRAIS.includes(p) || estLangue(p)) {
        e.respondWith(reseauDabord(req));
    } else if (STABLE.includes(p)) {
        e.respondWith(cacheDabord(req));
    }
    // Tout le reste - /ask, /me, /health, /admin - n'est pas intercepte :
    // aucun respondWith, donc le navigateur fait sa requete normalement.
});