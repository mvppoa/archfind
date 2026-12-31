"""Polite fetcher for the archfind documents collection.

Usage:
  python -I fetch.py get <url> <out_path>          download one file (checks robots.txt, waits between requests)
  python -I fetch.py text <url>                    print the page as plain text (for reading, no save)
  python -I fetch.py robots <url>                  say whether robots.txt allows the url

Every request waits at least DELAY seconds per host (state kept in .last_hit.json).
"""
import json, os, sys, time, urllib.request, urllib.robotparser, urllib.parse, html, re

UA = "archfind-research/0.1 (personal non-commercial research; polite crawler)"
DELAY = 4.0
HERE = os.path.dirname(os.path.abspath(__file__))
STATE = os.path.join(HERE, ".last_hit.json")
_robots = {}


def robots_ok(url):
    p = urllib.parse.urlparse(url)
    base = f"{p.scheme}://{p.netloc}"
    if base not in _robots:
        rp = urllib.robotparser.RobotFileParser()
        try:
            req = urllib.request.Request(base + "/robots.txt", headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=30) as r:
                rp.parse(r.read().decode("utf-8", "replace").splitlines())
        except Exception:
            rp.parse([])  # no robots.txt -> allowed
        _robots[base] = rp
    return _robots[base].can_fetch(UA, url)


def wait_host(url):
    host = urllib.parse.urlparse(url).netloc
    try:
        st = json.load(open(STATE))
    except Exception:
        st = {}
    gap = time.time() - st.get(host, 0)
    if gap < DELAY:
        time.sleep(DELAY - gap)
    st[host] = time.time()
    json.dump(st, open(STATE, "w"))


def fetch(url):
    if not robots_ok(url):
        raise SystemExit(f"ERRO: robots.txt proibe {url}")
    wait_host(url)
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                return r.read(), r.headers.get_content_charset() or "utf-8"
        except Exception as e:
            if attempt == 3:
                raise SystemExit(f"ERRO ao baixar {url}: {e}")
            time.sleep(5 * (attempt + 1))


def to_text(data, cs):
    s = data.decode(cs, "replace")
    s = re.sub(r"(?is)<(script|style).*?</\1>", "", s)
    s = re.sub(r"(?i)<br\s*/?>|</p>|</tr>|</h\d>|</li>|</div>", "\n", s)
    s = re.sub(r"<[^>]+>", " ", s)
    s = html.unescape(s)
    s = re.sub(r"[ \t]+", " ", s)
    return re.sub(r"\n\s*\n+", "\n\n", s).strip()


if __name__ == "__main__":
    cmd, url = sys.argv[1], sys.argv[2]
    if cmd == "robots":
        print("permitido" if robots_ok(url) else "PROIBIDO")
    elif cmd == "text":
        d, cs = fetch(url)
        sys.stdout.reconfigure(encoding="utf-8")
        print(to_text(d, cs))
    elif cmd == "get":
        out = sys.argv[3]
        d, cs = fetch(url)
        os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
        open(out, "wb").write(d)
        print(f"ok {len(d)} bytes -> {out}")
