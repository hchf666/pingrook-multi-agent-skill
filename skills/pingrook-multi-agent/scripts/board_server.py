"""Serve the board on a private loopback URL. No write or dispatch API."""

import json
import os
import secrets
import subprocess
import sys
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from board import EXAMPLE, HOME, snapshot

ASSETS = HOME / "board"


def server(source=EXAMPLE, routes=None, port=0, view=None):
    initial = snapshot(source, routes)
    folder = view or ASSETS
    prefix = "/" + secrets.token_urlsafe(24) + "/"
    assets = {
        "": ("text/html", (folder / "index.html").read_bytes()),
        "board.css": ("text/css", (folder / "board.css").read_bytes()),
        "board.js": ("text/javascript", (folder / "board.js").read_bytes()),
        "pingrook.ico": ("image/x-icon", (ASSETS / "pingrook.ico").read_bytes()),
    }

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def reply(self, status, mime, body):
            self.send_response(status)
            self.send_header("Content-Type", mime + "; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Cross-Origin-Resource-Policy", "same-origin")
            self.send_header("Content-Security-Policy",
                             "default-src 'none'; script-src 'self'; style-src 'self'; "
                             "connect-src 'self'; img-src 'self'; frame-ancestors 'none'; base-uri 'none'; "
                             "form-action 'none'")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if (self.headers.get("Host") != host or not self.path.startswith(prefix)
                    or self.headers.get("Origin", origin) != origin
                    or self.headers.get("Sec-Fetch-Site", "none") not in ("none", "same-origin")):
                return self.reply(404, "text/plain", b"Not found")
            key = self.path[len(prefix):]
            if key in assets:
                return self.reply(200, *assets[key])
            if key != "data":
                return self.reply(404, "text/plain", b"Not found")
            try:
                data = snapshot(source, routes)
                if (data["project"], data["mode"]) != (initial["project"], initial["mode"]):
                    raise ValueError("changed project")
                payload = json.dumps(data, allow_nan=False).encode()
            except (OSError, ValueError, TypeError, KeyError, RecursionError, IndexError, StopIteration):
                return self.reply(409, "text/plain", b"Cannot verify current project data")
            self.reply(200, "application/json", payload)

    http = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    host = f"127.0.0.1:{http.server_port}"
    origin = "http://" + host
    return http, origin + prefix


def shortcut(args):
    """Make an explicit local shortcut. Never write to a desktop or startup folder by default."""
    if os.name != "nt":
        raise ValueError("Windows only. Run board --open instead.")
    dest = args.shortcut.absolute()
    if dest.suffix.lower() != ".lnk" or dest.exists() or dest.is_symlink():
        raise ValueError("choose an unused .lnk filename")
    if not dest.parent.is_dir() or not 0 <= args.port <= 65535:
        raise ValueError("check the destination folder and port")
    snapshot(args.source or EXAMPLE, args.routes)
    cmd = ["-I", "-B", "-S", "-X", "utf8", str(HOME), "board", "--open", "--port", str(args.port)]
    if args.source:
        cmd.append(str(args.source.resolve(strict=True)))
    for option, path in (("--routes", args.routes), ("--view", args.view)):
        if path:
            cmd.extend([option, str(path.resolve(strict=True))])
    env = dict(os.environ, PR_OUT=str(dest), PR_EXE=sys.executable,
               PR_ARGS=subprocess.list2cmdline(cmd), PR_ICON=str(ASSETS / "pingrook.ico"))
    script = """
    $ErrorActionPreference = 'Stop'
    if (Test-Path -LiteralPath $env:PR_OUT) {throw 'Destination exists'}
    $link = (New-Object -ComObject WScript.Shell).CreateShortcut($env:PR_OUT)
    $link.TargetPath = $env:PR_EXE
    $link.Arguments = $env:PR_ARGS
    $link.IconLocation = $env:PR_ICON + ',0'
    $link.Description = 'Pingrook - local project board'
    $link.Save()
    """
    shell = os.path.join(os.environ["SystemRoot"], "System32", "WindowsPowerShell",
                         "v1.0", "powershell.exe")
    result = subprocess.run([shell, "-NoProfile", "-NonInteractive", "-Command", script],
                            env=env, creationflags=subprocess.CREATE_NO_WINDOW)
    if result.returncode or not dest.is_file():
        raise ValueError("Windows could not create this shortcut")
    print("Created", dest)


def serve(source, routes, port, launch, view=None):
    if not 0 <= port <= 65535:
        raise ValueError("bad port")
    http, url = server(source or EXAMPLE, routes, port, view)
    with http:
        print(url, flush=True)
        print("Pingrook · read-only local view · 只读工作台 · Ctrl+C to stop", flush=True)
        if launch:
            webbrowser.open(url)
        try:
            http.serve_forever()
        except KeyboardInterrupt:
            pass
