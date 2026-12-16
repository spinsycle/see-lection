#!/usr/bin/env python3
"""See-lection local helper: syncs a Discogs collection to catalog.json,
and bridges on-stream song requests into real Twitch chat.

Two independent modes, run separately:
    see_lection_local.py --sync      # pull Discogs collection -> catalog.json, git push
    see_lection_local.py --bridge    # while live: localhost listener -> Twitch IRC

Config lives in config.json next to this script (gitignored). Copy
config.example.json and fill it in.
"""
import argparse
import json
import socket
import ssl
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parent
CONFIG_PATH = HERE / "config.json"
CATALOG_PATH = REPO_ROOT / "catalog.json"

USER_AGENT = "SeeLection/1.0 +https://github.com/spinsycle/see-lection"


def load_config():
    if not CONFIG_PATH.exists():
        sys.exit(
            f"Missing {CONFIG_PATH}. Copy config.example.json to config.json and fill it in."
        )
    return json.loads(CONFIG_PATH.read_text())


# ---------- sync mode ----------

def discogs_get(path, token):
    req = urllib.request.Request(
        f"https://api.discogs.com{path}",
        headers={
            "User-Agent": USER_AGENT,
            "Authorization": f"Discogs token={token}",
        },
    )
    with urllib.request.urlopen(req) as resp:
        return json.load(resp)


def _map_release(item):
    info = item.get("basic_information", {})
    return {
        "id": item.get("id"),
        "artist": ", ".join(a.get("name", "") for a in info.get("artists", [])),
        "title": info.get("title", ""),
        "year": info.get("year"),
        "format": ", ".join(f.get("name", "") for f in info.get("formats", [])),
        "catno": info.get("labels", [{}])[0].get("catno", "") if info.get("labels") else "",
    }


def fetch_collection(username, token):
    releases = []
    page = 1
    while True:
        data = discogs_get(
            f"/users/{username}/collection/folders/0/releases?per_page=100&page={page}",
            token,
        )
        releases.extend(_map_release(item) for item in data.get("releases", []))
        pagination = data.get("pagination", {})
        if page >= pagination.get("pages", 1):
            break
        page += 1
        time.sleep(1)  # ponytail: fixed delay under Discogs' 60/min authed limit, no backoff logic needed at this scale
    return releases


def run_sync(config, push=True):
    releases = fetch_collection(config["discogs_username"], config["discogs_token"])
    CATALOG_PATH.write_text(json.dumps(releases, indent=2))
    print(f"Wrote {len(releases)} releases to {CATALOG_PATH}")
    if push:
        subprocess.run(["git", "add", "catalog.json"], cwd=REPO_ROOT, check=True)
        result = subprocess.run(
            ["git", "commit", "-m", f"catalog: sync {len(releases)} releases"],
            cwd=REPO_ROOT,
        )
        if result.returncode == 0:
            subprocess.run(["git", "push"], cwd=REPO_ROOT, check=True)
        else:
            print("Nothing to commit (catalog unchanged).")


# ---------- bridge mode ----------

class TwitchChat:
    """Minimal persistent IRC connection to Twitch chat (stdlib socket/ssl only)."""

    def __init__(self, bot_username, bot_oauth_token, channel):
        self.bot_username = bot_username
        self.bot_oauth_token = bot_oauth_token
        self.channel = channel.lower().lstrip("#")
        self.sock = None
        self.lock = threading.Lock()

    def connect(self):
        raw = socket.create_connection(("irc.chat.twitch.tv", 6697))
        self.sock = ssl.create_default_context().wrap_socket(raw, server_hostname="irc.chat.twitch.tv")
        self._send(f"PASS {self.bot_oauth_token}")
        self._send(f"NICK {self.bot_username}")
        self._send(f"JOIN #{self.channel}")

    def _send(self, line):
        self.sock.sendall((line + "\r\n").encode("utf-8"))

    def say(self, message):
        with self.lock:
            self._send(f"PRIVMSG #{self.channel} :{message}")

    def run_reader(self):
        """Background loop: respond to server PINGs so Twitch doesn't drop us."""
        buf = b""
        while True:
            chunk = self.sock.recv(4096)
            if not chunk:
                return
            buf += chunk
            while b"\r\n" in buf:
                line, buf = buf.split(b"\r\n", 1)
                text = line.decode("utf-8", "ignore")
                if text.startswith("PING"):
                    with self.lock:
                        self._send("PONG :tmi.twitch.tv")


def make_handler(chat):
    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            if self.path != "/request":
                self.send_response(404)
                self.end_headers()
                return
            length = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(length)
            try:
                payload = json.loads(body)
                requester = payload.get("requester", "someone")
                artist = payload.get("artist", "")
                title = payload.get("title", "")
                chat.say(f"{requester} requested: {artist} - {title}")
            except Exception as e:
                print(f"bridge: bad request payload: {e}")
            self.send_response(204)
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()

        def do_OPTIONS(self):
            self.send_response(204)
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Methods", "POST, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Content-Type")
            self.end_headers()

        def log_message(self, fmt, *args):
            print("bridge:", fmt % args)

    return Handler


def run_bridge(config):
    chat = TwitchChat(config["bot_username"], config["bot_oauth_token"], config["channel"])
    chat.connect()
    threading.Thread(target=chat.run_reader, daemon=True).start()
    server = HTTPServer(("127.0.0.1", 7474), make_handler(chat))
    print(f"Bridge listening on http://127.0.0.1:7474/request, posting to #{config['channel']}")
    server.serve_forever()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--sync", action="store_true", help="pull Discogs collection into catalog.json and git push")
    group.add_argument("--bridge", action="store_true", help="run the local chat-bridge listener while live")
    parser.add_argument("--no-push", action="store_true", help="with --sync, write catalog.json but skip git commit/push")
    args = parser.parse_args()

    config = load_config()
    if args.sync:
        run_sync(config, push=not args.no_push)
    elif args.bridge:
        run_bridge(config)


if __name__ == "__main__":
    main()
