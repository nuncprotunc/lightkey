"""Tests for scripts/link-watch.py against a small local web server, one case per kind of result.

    python3 scripts/test-link-watch.py

Each case is a page the local server answers in a set way: a page that is there, a 404, a redirect
to the same page, a redirect to a different page, a redirect to the home page, a 403, a sign-in page
that answers 200, a site that is down (its home page is not found either), and a page whose wording
changes in a small way and in a real way. It also checks the history: a replaced source keeps its
ID, a link checked by hand is not listed, and a link that could not be read is still recorded.
No outside site is contacted.
"""

import http.server
import importlib.util
import json
import socketserver
import sys
import tempfile
import threading
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("lw", HERE / "link-watch.py")
lw = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lw)
lw.PAUSE = 0
lw.TIMEOUT = 5

PAGE = "<html><head><title>{t}</title></head><body><nav>Menu Home Contact</nav><main>{m}</main><footer>Footer</footer></body></html>"
RULE = "<h1>How to apply</h1><p>You have 20 business days to ask for a review.</p>"


class Site(http.server.BaseHTTPRequestHandler):
    routes = {}

    def log_message(self, *args):
        pass

    def do_GET(self):
        code, headers, body = self.routes.get(self.path, (404, {}, PAGE.format(t="Page not found", m="Sorry")))
        self.send_response(code)
        for k, v in {"Content-Type": "text/html; charset=utf-8", **headers}.items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body.encode())


def serve(routes):
    handler = type("H", (Site,), {"routes": routes})
    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd.server_address[1]


up = serve({
    "/": (200, {}, PAGE.format(t="Home", m="Welcome")),
    "/rule": (200, {}, PAGE.format(t="How to apply", m=RULE)),
    "/same": (301, {"Location": "/same/"}, ""),
    "/same/": (200, {}, PAGE.format(t="Same page", m="Same")),
    "/old": (301, {"Location": "/new"}, ""),
    "/new": (200, {}, PAGE.format(t="New page", m="Moved here")),
    "/gone-home": (302, {"Location": "/"}, ""),
    "/refused": (403, {"Server": "AkamaiGHost"}, "Access denied"),
    "/staff": (200, {}, PAGE.format(t="Login - Squiz Matrix", m="Sign in")),
})
down = serve({})          # every page, the home page included, is "not found"
A, B = f"http://127.0.0.1:{up}", f"http://localhost:{down}"

failures = []


def expect(name, got, want):
    ok = got == want
    print(("PASS" if ok else "FAIL"), name, "->", got, "" if ok else f"(wanted {want})")
    if not ok:
        failures.append(name)


urls = [f"{A}/rule", f"{A}/missing", f"{A}/same", f"{A}/old", f"{A}/gone-home", f"{A}/refused", f"{A}/staff",
        f"{B}/one", f"{B}/two"]
res = lw.read(urls, high={f"{A}/rule"})
for r in res.values():
    r["class"] = lw.classify(r)
expect("a page that is there", res[f"{A}/rule"]["class"], "available")
expect("a genuine 404", res[f"{A}/missing"]["class"], "confirmed unavailable")
expect("a redirect to the same page", res[f"{A}/same"]["class"], "redirected, verified")
expect("a redirect to a different page", res[f"{A}/old"]["class"], "redirected, review required")
expect("a misleading redirect to the home page", res[f"{A}/gone-home"]["class"], "confirmed unavailable")
expect("a 403", res[f"{A}/refused"]["class"], "automated access refused")
expect("the 403 names the service that answered", res[f"{A}/refused"].get("server"), "Akamai")
expect("a sign-in page that answers 200", res[f"{A}/staff"]["class"], "authentication required")
expect("a whole site down: not counted as broken links", {res[f"{B}/one"]["class"], res[f"{B}/two"]["class"]},
       {"domain-level outage"})
expect("a high-risk page gets a wording code", bool(res[f"{A}/rule"].get("fp")), True)
expect("a low-risk page does not", "fp" in res[f"{A}/same"], False)

base = lw.fingerprint(PAGE.format(t="x", m=RULE))["fp"]
cosmetic = lw.fingerprint(PAGE.format(t="x", m=RULE.replace("days to", "days  to").replace(".", "!")
                                      + "<p>Last updated 3 March 2027</p>").replace("Menu", "Main menu"))["fp"]
real = lw.fingerprint(PAGE.format(t="x", m=RULE.replace("20 business", "30 business")))["fp"]
expect("a cosmetic change (spacing, punctuation, menu, 'last updated') keeps the code", cosmetic, base)
expect("a change of wording changes the code", real != base, True)

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    lw.ROOT, lw.SOURCES, lw.BY_HAND_FILE = root, root / "sources.json", root / "links-by-hand.json"
    (root / "sources.json").write_text(json.dumps({"sources": {"lk-0001": {
        "url": f"{A}/new", "risk": "high",
        "urls": [{"url": f"{A}/old", "from": "2026-12-21", "until": "2026-12-22", "reason": "moved"},
                 {"url": f"{A}/new", "from": "2026-12-22", "until": None, "reason": "replacement"}]}}}))
    reg = lw.register()
    expect("a replaced source keeps one ID for its old and new address", (reg[f"{A}/old"]["id"], reg[f"{A}/new"]["id"]),
           ("lk-0001", "lk-0001"))
    (root / "links-by-hand.json").write_text(json.dumps({f"{A}/refused": {"checked": "2027-02-01", "result": "ok"}}))
    links = {f"{A}/refused": {"state": "unread", "why": "the site answered 403", "since": "2026-12-01", "pages": ["p"]},
             f"{A}/other": {"state": "unread", "why": "the site answered 403", "since": "2026-12-01", "pages": ["p"]}}
    listed = [row[1] for row in lw.problems(links, "2027-02-10")]
    expect("a link checked by hand recently is not listed", f"{A}/refused" in listed, False)
    expect("a link nobody could read for weeks is listed", f"{A}/other" in listed, True)
    lw.record_observations({f"{A}/refused": {**res[f"{A}/refused"], "class": "automated access refused"},
                            f"{B}/one": {**res[f"{B}/one"]}}, "2026-12-22")
    lines = [json.loads(x) for x in (root / "observations" / "2026.jsonl").read_text().splitlines()]
    expect("a link that could not be read is still recorded", [x["class"] for x in lines if x["url"].endswith("/refused")],
           ["automated access refused"])
    inc = [json.loads(x) for x in (root / "observations" / "incidents.jsonl").read_text().splitlines()]
    expect("a site that was down is recorded once, as an incident", [(x["host"], x["links_affected"]) for x in inc],
           [("localhost", 1)])
    lw.record_observations({f"{A}/rule": res[f"{A}/rule"]}, "2026-12-29")
    expect("a later run adds to the history and never rewrites it",
           len((root / "observations" / "2026.jsonl").read_text().splitlines()), 3)

print(f"\n{len(failures)} failed" if failures else "\nAll link watch cases passed.")
sys.exit(1 if failures else 0)
