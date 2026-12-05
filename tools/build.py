#!/usr/bin/env python3
"""Bangun aplikasi PWA WorkTrack dari file Apps Script.

Pemakaian: python3 build.py <folder-sumber-apps-script> <folder-keluaran> <URL-exec>
"""
import re, sys, os, json

src, out, api_url = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(out, exist_ok=True)

def read(name):
    return open(os.path.join(src, name + '.html'), encoding='utf-8').read()

html = read('Index')
for _ in range(4):
    html = re.sub(r"<\?!=\s*include_\('(\w+)'\);\s*\?>", lambda m: read(m.group(1)), html)
assert '<?' not in html, 'Masih ada scriptlet Apps Script'

# Hapus metadata C2PA besar di logo SVG (tidak perlu di aplikasi).
html = re.sub(r'<metadata>.*?</metadata>', '', html, flags=re.S)
html = html.replace('<base target="_top">', '')

shim = """
  <script>
  /* WorkTrack PWA: pengganti google.script.run memakai fetch ke Apps Script. */
  window.WT_API_URL = %s;
  (function () {
    function call(fn, args) {
      return fetch(window.WT_API_URL, {
        method: 'POST',
        headers: { 'Content-Type': 'text/plain;charset=utf-8' },
        body: JSON.stringify({ fn: fn, args: args }),
        credentials: 'omit',
        redirect: 'follow',
        cache: 'no-store'
      }).then(function (r) {
        if (!r.ok) throw new Error('Server sedang bermasalah (' + r.status + '). Coba lagi.');
        return r.json();
      }).then(function (j) {
        if (!j.ok) throw new Error(j.error || 'Terjadi kesalahan.');
        return j.data;
      }, function (e) {
        if (e && /fetch|network|load failed/i.test(e.message || '')) {
          throw new Error('Gagal terhubung ke server. Periksa koneksi internet Anda.');
        }
        throw e;
      });
    }
    function runner() {
      var ok = null, fail = null, proxy;
      proxy = new Proxy({}, {
        get: function (t, key) {
          if (key === 'withSuccessHandler') return function (h) { ok = h; return proxy; };
          if (key === 'withFailureHandler') return function (h) { fail = h; return proxy; };
          return function () {
            var args = Array.prototype.slice.call(arguments);
            call(String(key), args)
              .then(function (d) { if (ok) ok(d); })
              .catch(function (e) { if (fail) fail({ message: e.message || String(e) }); });
          };
        }
      });
      return proxy;
    }
    window.google = { script: {
      get run() { return runner(); },
      url: { getLocation: function (cb) {
        var p = {};
        new URLSearchParams(location.search).forEach(function (v, k) { p[k] = v; });
        if (p.reset && history.replaceState) {
          history.replaceState(null, '', location.pathname);
        }
        cb({ parameter: p, hash: location.hash.slice(1) });
      } }
    } };
    if ('serviceWorker' in navigator) {
      window.addEventListener('load', function () {
        navigator.serviceWorker.register('sw.js').catch(function () {});
      });
    }
  })();
  </script>
""" % json.dumps(api_url)

head_extra = """
  <title>WorkTrack</title>
  <meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
  <meta name="theme-color" content="#0F766E">
  <meta name="description" content="Personal Work & Routine Management">
  <meta name="apple-mobile-web-app-capable" content="yes">
  <meta name="mobile-web-app-capable" content="yes">
  <meta name="apple-mobile-web-app-title" content="WorkTrack">
  <meta name="apple-mobile-web-app-status-bar-style" content="default">
  <link rel="manifest" href="manifest.webmanifest">
  <link rel="icon" href="icon.svg" type="image/svg+xml">
  <link rel="apple-touch-icon" href="icon-180.png">
"""
html = html.replace('<meta charset="UTF-8">', '<meta charset="UTF-8">' + head_extra + shim, 1)
open(os.path.join(out, 'index.html'), 'w', encoding='utf-8').write(html)

svg = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128">
<rect x="0" y="0" width="128" height="128" rx="28" fill="#0F766E"/>
<path d="M33 48 L46 85 L64 57 L80 85 L96 41" fill="none" stroke="#FFFFFF" stroke-width="9" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M75 33 L83 41 L97 25" fill="none" stroke="#99F6E4" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/>
</svg>
"""
open(os.path.join(out, 'icon.svg'), 'w').write(svg)
from PIL import Image, ImageDraw

def draw_icon(size, maskable=False):
    k = 4  # supersampling
    S = size * k
    img = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    u = S / 128.0
    if maskable:
        d.rectangle([0, 0, S, S], fill='#0F766E')
        sc, off = 0.8 * u, 12.8 * u
    else:
        d.rounded_rectangle([0, 0, S - 1, S - 1], radius=28 * u, fill='#0F766E')
        sc, off = u, 0
    def line(points, width, color):
        pts = [(off + x * sc, off + y * sc) for x, y in points]
        w = width * sc
        d.line(pts, fill=color, width=int(round(w)), joint='curve')
        for x, y in pts:
            d.ellipse([x - w / 2, y - w / 2, x + w / 2, y + w / 2], fill=color)
    line([(33, 48), (46, 85), (64, 57), (80, 85), (96, 41)], 9, '#FFFFFF')
    line([(75, 33), (83, 41), (97, 25)], 6, '#99F6E4')
    return img.resize((size, size), Image.LANCZOS)

for size in (180, 192, 512):
    draw_icon(size).save(os.path.join(out, f'icon-{size}.png'))
draw_icon(512, True).save(os.path.join(out, 'icon-maskable-512.png'))

manifest = {
    "name": "WorkTrack",
    "short_name": "WorkTrack",
    "description": "Personal Work & Routine Management",
    "lang": "id",
    "start_url": "./",
    "scope": "./",
    "display": "standalone",
    "background_color": "#F8FAFC",
    "theme_color": "#0F766E",
    "icons": [
        {"src": "icon-192.png", "sizes": "192x192", "type": "image/png"},
        {"src": "icon-512.png", "sizes": "512x512", "type": "image/png"},
        {"src": "icon-maskable-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"}
    ]
}
json.dump(manifest, open(os.path.join(out, 'manifest.webmanifest'), 'w'), indent=2)

sw = """/* WorkTrack service worker: tampilan aplikasi tersimpan, data selalu dari server. */
const CACHE = 'worktrack-v%s';
const SHELL = ['./', 'index.html', 'manifest.webmanifest', 'icon.svg', 'icon-192.png', 'icon-512.png'];

self.addEventListener('install', e => {
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(SHELL)).then(() => self.skipWaiting()));
});

self.addEventListener('activate', e => {
  e.waitUntil(caches.keys().then(keys => Promise.all(
    keys.filter(k => k !== CACHE).map(k => caches.delete(k))
  )).then(() => self.clients.claim()));
});

self.addEventListener('fetch', e => {
  const req = e.request;
  if (req.method !== 'GET' || new URL(req.url).origin !== location.origin) return;
  // Utamakan versi terbaru dari jaringan, pakai cache saat offline.
  e.respondWith(
    fetch(req).then(res => {
      const copy = res.clone();
      caches.open(CACHE).then(c => c.put(req, copy));
      return res;
    }).catch(() => caches.match(req).then(r => r || caches.match('index.html')))
  );
});
""" % str(abs(hash(html)) % 10**8)
open(os.path.join(out, 'sw.js'), 'w').write(sw)
open(os.path.join(out, '.nojekyll'), 'w').write('')
print('OK', out, len(html), 'bytes index.html')
