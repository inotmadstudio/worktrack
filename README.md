# WorkTrack (PWA)

Aplikasi web WorkTrack yang bisa dipasang di HP dan laptop. Tampilan ada di repository ini (GitHub Pages); data dan login PIN tetap di Google Sheet lewat Google Apps Script.

- `index.html`: aplikasi (dibangun dari file Apps Script dengan `tools/build.py`).
- `sw.js`, `manifest.webmanifest`, `icon-*`: berkas PWA.

Membangun ulang setelah file Apps Script berubah:

```
python3 tools/build.py <folder-apps-script> . <URL-exec-Apps-Script>
```
