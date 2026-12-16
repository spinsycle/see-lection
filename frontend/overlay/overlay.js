const MAX_QUEUE = 8;
const queue = [];

function render() {
  const list = document.getElementById("queue");
  list.innerHTML = "";
  queue.forEach((r) => {
    const li = document.createElement("li");
    li.textContent = `${r.requester}: ${r.artist} - ${r.title}`;
    list.appendChild(li);
  });
}

function notifyLocalBridge(request) {
  // Only succeeds in the streamer's own browser tab, where see_lection_local.py
  // --bridge happens to be listening on localhost. Every viewer's fetch here
  // just fails silently, which is fine - they have no local server.
  fetch("http://localhost:7474/request", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(request),
  }).catch(() => {});
}

window.Twitch.ext.onAuthorized(() => {
  window.Twitch.ext.listen("broadcast", (target, contentType, message) => {
    let request;
    try {
      request = JSON.parse(message);
    } catch (e) {
      return;
    }
    queue.unshift(request);
    queue.length = Math.min(queue.length, MAX_QUEUE);
    render();
    notifyLocalBridge(request);
  });
});
