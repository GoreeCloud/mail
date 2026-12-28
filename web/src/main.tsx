// SPDX-License-Identifier: Apache-2.0
import { createThemeController } from '@goreecloud/ui/foundation';
import { StrictMode, useEffect, useState } from 'react';
import { createRoot } from 'react-dom/client';
import { App } from './app';
import { onPrefs, prefs } from './prefs';
import { start } from './store';

const page = document.documentElement, look = () => ({ mode: prefs().theme, transparency: prefs().glass ? 'auto' : 'reduce' }) as const;
const theme = createThemeController(page, look());
const size = () => { page.dataset.text = prefs().text; };
size();
onPrefs(() => { theme.update(look()); size(); });

// A new version comes completely, next to the old one, and starts when somebody says so or opens Mail again.
let ready: ((f: () => void) => void) | undefined;
function Root() {
  const [update, set] = useState<(() => void) | null>(null);
  useEffect(() => { ready = (f) => set(() => f); void start(); }, []);
  return <App update={update} />;
}
createRoot(document.getElementById('root')!).render(<StrictMode><Root /></StrictMode>);

if ('serviceWorker' in navigator) {
  // The very first version takes over without a word. After that, a change of versions needs a fresh page.
  let had = !!navigator.serviceWorker.controller, going = false;
  navigator.serviceWorker.addEventListener('controllerchange', () => { if (had && !going) { going = true; location.reload(); } had = true; });
  navigator.serviceWorker.register('/sw.js', { updateViaCache: 'none' }).then((r) => {
    const look = (w: ServiceWorker | null) => { if (w && r.active) { const f = () => { if (w.state === 'installed') ready?.(() => { had = true; w.postMessage('go'); }); }; f(); w.addEventListener('statechange', f); } };
    look(r.waiting);
    r.addEventListener('updatefound', () => look(r.installing));
    setInterval(() => { if (!document.hidden) void r.update().catch(() => {}); }, 3600000);
  }).catch(() => { /* Then it works as a page, but not without a connection. */ });
}
