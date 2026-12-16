// Shared helpers used by panel.js / overlay.js / config.js.
// No build step, no framework - plain browser JS.

const DEFAULT_CATALOG_URL = "https://raw.githubusercontent.com/spinsycle/see-lection/main/catalog.json";

function getBroadcasterConfig() {
  // Returns a Promise that resolves with {catalogUrl} once Twitch has the
  // broadcaster config segment available (or the default, if unset).
  return new Promise((resolve) => {
    const read = () => {
      const seg = window.Twitch.ext.configuration.broadcaster;
      if (seg && seg.content) {
        try {
          resolve(JSON.parse(seg.content));
          return true;
        } catch (e) {
          // fall through to default below
        }
      }
      return false;
    };
    if (read()) return;
    window.Twitch.ext.configuration.onChanged(() => {
      read() || resolve({ catalogUrl: DEFAULT_CATALOG_URL });
    });
    // If broadcaster never configured anything, resolve with the default
    // shortly after auth rather than waiting forever.
    setTimeout(() => resolve({ catalogUrl: DEFAULT_CATALOG_URL }), 3000);
  });
}

async function fetchCatalog(catalogUrl) {
  const res = await fetch(catalogUrl || DEFAULT_CATALOG_URL);
  if (!res.ok) throw new Error(`catalog fetch failed: ${res.status}`);
  return res.json();
}

function filterCatalog(catalog, query) {
  const q = query.trim().toLowerCase();
  if (!q) return catalog;
  return catalog.filter((r) =>
    [r.artist, r.title, r.format, r.catno, String(r.year || "")]
      .join(" ")
      .toLowerCase()
      .includes(q)
  );
}
