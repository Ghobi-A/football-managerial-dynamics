"""Local preview server that sends the same security headers as vercel.json."""

import http.server
import json
from pathlib import Path

HEADERS = json.loads((Path(__file__).parent / "vercel.json").read_text())["headers"][0]["headers"]


class Handler(http.server.SimpleHTTPRequestHandler):
    """Static handler that adds the production security headers."""

    def end_headers(self) -> None:
        """Append the production headers before finishing the response."""
        for header in HEADERS:
            self.send_header(header["key"], header["value"])
        super().end_headers()


if __name__ == "__main__":
    import functools

    handler = functools.partial(Handler, directory=str(Path(__file__).parent))
    http.server.ThreadingHTTPServer(("127.0.0.1", 8766), handler).serve_forever()
