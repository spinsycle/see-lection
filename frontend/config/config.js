window.Twitch.ext.onAuthorized(async () => {
  const urlField = document.getElementById("catalogUrl");
  const status = document.getElementById("status");

  const current = await getBroadcasterConfig();
  urlField.value = current.catalogUrl;

  document.getElementById("saveBtn").addEventListener("click", () => {
    const value = urlField.value.trim() || DEFAULT_CATALOG_URL;
    window.Twitch.ext.configuration.set("broadcaster", "1", JSON.stringify({ catalogUrl: value }));
    status.textContent = "Saved.";
    setTimeout(() => (status.textContent = ""), 2000);
  });
});
