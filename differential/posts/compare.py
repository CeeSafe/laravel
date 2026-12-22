#!/usr/bin/env python3
"""Runs the posts example on Laravel for Rust (rust/) and on this port (ceesafe/), sends both the same requests over
HTTP, and compares the answers: status, the headers that carry behaviour, the names of the cookies set, and the body.

Build both first:
    (cd rust && cargo build --release)
    (cd ceesafe && ceesafec build --cc clang)
then run `python3 compare.py`. It exits 0 when every answer matches. `-v` prints each exchange.

What differs by nature is left out: cookie values (encrypted with fresh nonces), Date, Content-Length of bodies that
are compared after normalising, and Server. So is what the port does otherwise on purpose: the order of the methods in
Allow, which has no meaning; Allow on a 404, which Laravel for Rust's router adds though the path has no methods; and
the parser's own words after "Invalid JSON body", which the port leaves out.
"""
import http.client
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import time
import urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
KEY = "base64:" + "N3N3N3N3N3N3N3N3N3N3N3N3N3N3N3N3N3N3N3N3N3c="
SIDES = {
    "rust": (os.path.join(HERE, "rust"), "target/release/posts-rust", 8301),
    "ceesafe": (os.path.join(HERE, "ceesafe"), "out/posts", 8302),
}
# The headers whose values are compared; every other header is ignored.
COMPARED = ["content-type", "location", "x-inertia", "x-inertia-location", "vary", "x-csrf-error", "allow"]
SAME_ORIGIN = {"sec-fetch-site": "same-origin"}
FORM = {"content-type": "application/x-www-form-urlencoded"}
INERTIA = {"x-inertia": "true"}
JSON = {"accept": "application/json"}
# Answers known to differ, with why; they are shown but don't fail the run.
KNOWN = {
    "options, no api route": "the port answers every path under /api in JSON, and has no CORS middleware",
}


def scenario():
    """The requests, in order: (label, method, path, headers, body)."""
    long_title = "x" * 256
    form = lambda **fields: urllib.parse.urlencode(fields)
    return [
        ("first visit", "GET", "/posts", {}, None),
        ("inertia visit", "GET", "/posts", INERTIA, None),
        ("store, invalid", "POST", "/posts", {**FORM, **SAME_ORIGIN, "referer": "http://localhost/posts"},
         form(title="", body="")),
        ("the errors are flashed", "GET", "/posts", INERTIA, None),
        ("they last one request", "GET", "/posts", INERTIA, None),
        ("store", "POST", "/posts", {**FORM, **SAME_ORIGIN}, form(title="Hello", body="World <b>bold</b>")),
        ("show", "GET", "/posts/1", INERTIA, None),
        ("show, first visit", "GET", "/posts/1", {}, None),
        ("store, invalid JSON", "POST", "/posts", {**JSON, **SAME_ORIGIN, "content-type": "application/json"},
         json.dumps({"title": long_title, "body": "x"})),
        ("update by Inertia", "PUT", "/posts/1", {**FORM, **SAME_ORIGIN, **INERTIA},
         form(title="Changed", body="Again")),
        ("updated", "GET", "/posts/1", INERTIA, None),
        ("update, invalid", "PUT", "/posts/1", {**FORM, **SAME_ORIGIN, "referer": "http://localhost/posts/1"},
         form(title=long_title, body="Again")),
        ("old input and errors", "GET", "/posts/1", INERTIA, None),
        ("second post", "POST", "/posts", {**FORM, **SAME_ORIGIN}, form(title="Second", body="Two")),
        ("both listed", "GET", "/posts", INERTIA, None),
        ("missing, Inertia", "GET", "/posts/9", INERTIA, None),
        ("missing, page", "GET", "/posts/9", {}, None),
        ("missing, JSON", "GET", "/posts/9", JSON, None),
        ("not a key", "GET", "/posts/abc", INERTIA, None),
        ("update missing", "PUT", "/posts/9", {**FORM, **SAME_ORIGIN}, form(title="a", body="b")),
        ("destroy by Inertia", "DELETE", "/posts/1", {**SAME_ORIGIN, **INERTIA}, None),
        ("destroyed", "GET", "/posts/1", INERTIA, None),
        ("one left", "GET", "/posts", INERTIA, None),
        ("forged", "POST", "/posts", {**FORM, "sec-fetch-site": "cross-site"}, form(title="a", body="b")),
        ("forged, JSON", "POST", "/posts", {**FORM, **JSON, "sec-fetch-site": "cross-site"}, form(title="a", body="b")),
        ("no route", "GET", "/nothing/here", {}, None),
        ("no route, JSON", "GET", "/nothing/here", JSON, None),
        ("wrong method", "PATCH", "/posts", {**FORM, **SAME_ORIGIN}, form(title="a", body="b")),
        ("wrong method, JSON", "PATCH", "/posts", {**JSON, **SAME_ORIGIN}, None),
        ("wrong method on a post", "POST", "/posts/2", {**FORM, **SAME_ORIGIN}, form(title="a", body="b")),
        ("options", "OPTIONS", "/posts", {}, None),
        ("options of a post", "OPTIONS", "/posts/2", {}, None),
        ("options, no route", "OPTIONS", "/nothing/here", {}, None),
        ("options, no api route", "OPTIONS", "/api/nothing", {}, None),
        ("another method, no route", "PATCH", "/nothing/here", {**JSON, **SAME_ORIGIN}, None),
        ("head", "HEAD", "/posts", {}, None),
        ("head, no route", "HEAD", "/nothing/here", {}, None),
        ("store, title a number", "POST", "/posts", {**JSON, **SAME_ORIGIN, "content-type": "application/json"},
         json.dumps({"title": 7, "body": "x"})),
        ("store, title a boolean", "POST", "/posts", {**JSON, **SAME_ORIGIN, "content-type": "application/json"},
         json.dumps({"title": True, "body": "x"})),
        ("store, title a list", "POST", "/posts", {**JSON, **SAME_ORIGIN, "content-type": "application/json"},
         json.dumps({"title": ["a"], "body": "x"})),
        ("store, malformed JSON", "POST", "/posts", {**JSON, **SAME_ORIGIN, "content-type": "application/json"},
         '{"title": '),
        ("store, no JSON at all", "POST", "/posts", {**JSON, **SAME_ORIGIN, "content-type": "application/json"}, ""),
        ("store, JSON that is a list", "POST", "/posts", {**JSON, **SAME_ORIGIN, "content-type": "application/json"},
         "[1]"),
        ("store, malformed JSON, page", "POST", "/posts", {**SAME_ORIGIN, "content-type": "application/json"}, "{"),
        ("forged, malformed JSON", "POST", "/posts",
         {**JSON, "content-type": "application/json", "sec-fetch-site": "cross-site"}, "{"),
    ]


def free(port):
    with socket.socket() as s:
        return s.connect_ex(("127.0.0.1", port)) != 0


def start(side):
    directory, binary, port = SIDES[side]
    # The database and the server's log, made afresh for each run.
    database = os.path.join(directory, "storage")
    shutil.rmtree(database, ignore_errors=True)
    os.makedirs(database)
    env = {
        "PATH": os.environ.get("PATH", ""),
        "HOME": os.environ.get("HOME", ""),
        "APP_NAME": "Laravel",
        "APP_ENV": "production",
        "APP_DEBUG": "false",
        "APP_KEY": KEY,
        "APP_URL": "http://localhost",
        "DB_CONNECTION": "sqlite",
        "DATABASE_URL": "sqlite://storage/database.sqlite?mode=rwc",
        "SESSION_DRIVER": "cookie",
        "SERVER_PORT": str(port),
        "LOG_LEVEL": "error",
        "RUST_LOG": "error",
    }
    program = os.path.join(directory, binary)
    migrated = subprocess.run([program, "migrate", "--force"], cwd=directory, env=env, capture_output=True, text=True)
    if migrated.returncode != 0:
        sys.exit(f"{side}: migrate failed:\n{migrated.stdout}{migrated.stderr}")
    if not free(port):
        sys.exit(f"{side}: port {port} is taken")
    log = open(os.path.join(database, "serve.log"), "w")
    server = subprocess.Popen([program, "serve", "--port", str(port)], cwd=directory, env=env, stdout=log, stderr=log)
    for _ in range(200):
        if not free(port):
            return server, port
        if server.poll() is not None:
            break
        time.sleep(0.05)
    server.kill()
    sys.exit(f"{side}: the server did not start; see {log.name}")


def send(port, jar, method, path, headers, body):
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
    sent = {"host": "localhost", **headers}
    if jar:
        sent["cookie"] = "; ".join(f"{k}={v}" for k, v in jar.items())
    connection.request(method, path, body=body.encode() if body is not None else None, headers=sent)
    response = connection.getresponse()
    data = response.read()
    fields = response.getheaders()
    connection.close()
    cookies = []
    for name, value in fields:
        if name.lower() == "set-cookie":
            pair = value.split(";", 1)[0]
            cookie, _, content = pair.partition("=")
            cookies.append(cookie.strip())
            if content == "" or "max-age=0" in value.lower() or "expires=thu, 01 jan 1970" in value.lower():
                jar.pop(cookie.strip(), None)
            else:
                jar[cookie.strip()] = content
    headers = {}
    for name in COMPARED:
        values = [v for k, v in fields if k.lower() == name]
        if values:
            headers[name] = ", ".join(values)
    if "allow" in headers:
        headers["allow"] = ",".join(sorted(headers["allow"].replace(" ", "").split(",")))
        if response.status == 404:
            del headers["allow"]
    return {"status": response.status, "headers": headers, "cookies": sorted(set(cookies)), "body": normalise(data)}


PAGE = re.compile(rb'<script data-page="app" type="application/json">(.*?)</script>', re.S)


def normalise(data):
    """The body as a value to compare: JSON parsed, an Inertia document's page object parsed, else the text."""
    text = data.strip()
    try:
        if not text:
            return {"empty": True}
        value = json.loads(text)
        if isinstance(value, dict) and str(value.get("message", "")).startswith("Invalid JSON body: "):
            value["message"] = "Bad Request"
        return {"json": value}
    except ValueError:
        pass
    found = PAGE.search(data)
    if found:
        page = json.loads(found.group(1))
        rest = PAGE.sub(b"<script data-page>", data).decode("utf-8", "replace")
        return {"page": page, "document": rest}
    return {"text": data.decode("utf-8", "replace")}


def run(side):
    server, port = start(side)
    jar = {}
    answers = []
    try:
        for label, method, path, headers, body in scenario():
            answers.append((label, method, path, send(port, jar, method, path, headers, body)))
    finally:
        server.terminate()
        server.wait(timeout=10)
    return answers


def main():
    verbose = "-v" in sys.argv
    results = {side: run(side) for side in SIDES}
    differ = 0
    known = 0
    for (label, method, path, rust), (_, _, _, cee) in zip(results["rust"], results["ceesafe"]):
        same = rust == cee
        expected = not same and label in KNOWN
        differ += not same and not expected
        known += expected
        print(f"{'ok  ' if same else 'KNOWN' if expected else 'DIFF'} {method} {path} ({label})")
        if expected:
            print(f"    {KNOWN[label]}")
        elif verbose or not same:
            for key in ["status", "headers", "cookies", "body"]:
                if verbose or rust[key] != cee[key]:
                    print(f"    {key}:\n      rust:    {json.dumps(rust[key])[:2000]}\n      ceesafe: {json.dumps(cee[key])[:2000]}")
    total = len(results["rust"])
    print(f"{total - differ - known} of {total} answers match, {known} known to differ, {differ} differ")
    return 1 if differ else 0


if __name__ == "__main__":
    sys.exit(main())
