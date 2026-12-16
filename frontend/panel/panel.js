let catalog = [];

function render(results) {
  const list = document.getElementById("results");
  list.innerHTML = "";
  results.slice(0, 50).forEach((r) => {
    const li = document.createElement("li");
    li.innerHTML = `<span>${r.artist} - ${r.title} (${r.year || "?"})</span>`;
    const btn = document.createElement("button");
    btn.textContent = "Request";
    btn.addEventListener("click", () => requestTrack(r));
    li.appendChild(btn);
    list.appendChild(li);
  });
}

function requestTrack(release) {
  const requester = document.getElementById("requesterName").value.trim() || "a viewer";
  const payload = {
    requester,
    artist: release.artist,
    title: release.title,
    releaseId: release.id,
    ts: Date.now(),
  };
  window.Twitch.ext.send("broadcast", "application/json", payload);
  document.getElementById("status").textContent = `Requested: ${release.artist} - ${release.title}`;
  setTimeout(() => (document.getElementById("status").textContent = ""), 3000);
}

window.Twitch.ext.onAuthorized(async () => {
  const config = await getBroadcasterConfig();
  try {
    catalog = await fetchCatalog(config.catalogUrl);
    render(catalog);
  } catch (e) {
    document.getElementById("status").textContent = "Couldn't load the catalog.";
  }

  document.getElementById("search").addEventListener("input", (e) => {
    render(filterCatalog(catalog, e.target.value));
  });
});
