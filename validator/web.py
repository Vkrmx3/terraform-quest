"""Serve only the built browser page and its declared asset types, never the source tree."""

import re
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse

DIST = Path(__file__).resolve().parents[1] / "web" / "dist"
POLICY = (
    "default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
    "img-src 'self'; connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
)
TYPES = {"js": "text/javascript", "css": "text/css", "svg": "image/svg+xml"}


def mount_web(app: FastAPI):
    @app.api_route("/", methods=["GET", "HEAD"])
    def index():
        path = DIST / "index.html"
        if not path.is_file():
            raise HTTPException(503, "Build the browser page with tools\\tasks.cmd web-build.")
        return FileResponse(
            path,
            media_type="text/html",
            headers={
                "Content-Security-Policy": POLICY,
                "Cache-Control": "no-cache",
                "X-Content-Type-Options": "nosniff",
            },
        )

    @app.api_route("/assets/{name}", methods=["GET", "HEAD"])
    def asset(name: str):
        match = re.fullmatch(r"[a-zA-Z0-9_-]+\.(js|css|svg)", name)
        directory = DIST / "assets"
        path = (directory / name).resolve()
        if not match or path.parent != directory.resolve() or not path.is_file():
            raise HTTPException(404, "Not Found")
        return FileResponse(
            path, media_type=TYPES[match[1]], headers={"X-Content-Type-Options": "nosniff"}
        )
