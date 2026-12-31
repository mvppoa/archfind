"""Shared helpers: polite HTTP, provenance CSV, size accounting."""
import csv, json, os, re, time, urllib.parse, urllib.request, urllib.error

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAPS = os.path.join(ROOT, "maps")
CSV_PATH = os.path.join(MAPS, "sources.csv")
UA = "archfind-historic-map-collector/1.0 (private research archive; python-urllib)"
FIELDS = ["filename", "title", "date", "year", "creator", "source_institution",
          "original_url", "download_url", "licence", "bytes", "notes"]

_last = {}


def polite(host, gap):
    t = _last.get(host, 0)
    wait = gap - (time.time() - t)
    if wait > 0:
        time.sleep(wait)
    _last[host] = time.time()


def get(url, gap=1.0, tries=5, timeout=120, raw=False):
    host = urllib.parse.urlparse(url).netloc
    for i in range(tries):
        polite(host, gap)
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            r = urllib.request.urlopen(req, timeout=timeout)
            return r if raw else r.read()
        except urllib.error.HTTPError as e:
            if e.code in (429, 503, 502, 500, 504):
                ra = e.headers.get("Retry-After")
                s = max(int(ra) if ra and ra.isdigit() else 0, 30 * (i + 1))
                print(f"  HTTP {e.code} {host}, waiting {s}s", flush=True)
                time.sleep(min(s, 900))
                _last[host] = time.time()
                continue
            raise
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            print(f"  net error {e}, retry", flush=True)
            time.sleep(5 * (i + 1))
    raise RuntimeError(f"failed after {tries} tries: {url}")


def get_json(url, gap=1.0):
    return json.loads(get(url, gap=gap))


def download(url, dest, gap=1.0, max_bytes=None):
    """Stream to dest.part then rename. Returns bytes or None if skipped."""
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    r = get(url, gap=gap, raw=True, timeout=300)
    n = 0
    tmp = dest + ".part"
    with open(tmp, "wb") as f:
        while True:
            b = r.read(1 << 20)
            if not b:
                break
            n += len(b)
            if max_bytes and n > max_bytes:
                f.close()
                os.replace(tmp, tmp + ".toobig")  # left for manual cleanup
                return None
            f.write(b)
    os.replace(tmp, dest)
    return n


def safe(s, n=90):
    s = re.sub(r"<[^>]+>", "", s or "")
    s = re.sub(r"[^\w\-. ]+", "_", s, flags=re.UNICODE).strip(" ._")
    s = re.sub(r"[\s_]+", "_", s)
    return s[:n] or "map"


def strip_html(s):
    s = re.sub(r"<[^>]+>", "", str(s) if s is not None else "")
    return re.sub(r"\s+", " ", s).strip()


def year_of(s):
    m = re.findall(r"(?<!\d)(1[0-8]\d\d|1[0-9]\d\d|[1-9]\d{2})(?!\d)", s or "")
    ys = [int(x) for x in m if 100 <= int(x) <= 1950]
    return min(ys) if ys else None


def existing_rows():
    if not os.path.exists(CSV_PATH):
        return []
    with open(CSV_PATH, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def append_row(row):
    new = not os.path.exists(CSV_PATH)
    with open(CSV_PATH, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if new:
            w.writeheader()
        w.writerow({k: row.get(k, "") for k in FIELDS})


def total_bytes():
    t = 0
    for dp, _, fs in os.walk(MAPS):
        for x in fs:
            if not x.endswith((".part", ".toobig")):
                t += os.path.getsize(os.path.join(dp, x))
    return t
