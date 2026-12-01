"""Akuisisi sumber BPS yang butuh langkah ekstra.

Dua kasus tidak bisa ditangani `curl` biasa:

1. **PDF publikasi BPS** - `webapi.bps.go.id/download.php?f=<token>` menolak
   token yang diambil tanpa cookie session yang sama. Token diambil dari
   `href` di halaman publikasi, jadi harus: ambil halaman (dengan cookie jar)
   -> ambil token -> unduh PDF (dengan cookie jar yang sama).
2. **Tabel Statistik BPS** - halaman HTML menyematkan payload JSON sebagai
   string escape (`{\"datacontent\":...}`). File raw yang dipakai pipeline
   adalah rekonstruksi payload itu dalam bentuk JSON tertentu, bukan HTML.

Modul ini tidak menulis ke data/raw secara langsung; pemanggil yang
mengatur lokasi file.
"""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

UA = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/125.0 Safari/537.36"
)

TOKEN_RE = re.compile(r"download\.php\?f=([^\"'\\]+)")

# Urutan kunci file raw Tabel Statistik BPS. Harus persis seperti ini supaya
# file hasil unduhan ulang identik byte dengan snapshot di data/raw.
TABLE_KEY_ORDER = [
    "source_url", "table_id_encoded", "table_id", "domain_code", "mfd",
    "satker", "last_update", "title", "unit", "subject", "note", "vervar",
    "tahun", "turtahun", "turvar", "listTahun", "datacontent",
]

NOTE_MAX_CHARS = 600


def _run(cmd: list[str], timeout: int) -> tuple[int, bytes, str]:
    proc = subprocess.run(cmd, capture_output=True, timeout=timeout)
    return proc.returncode, proc.stdout, (proc.stderr or b"").decode("utf-8", "replace")


def _curl_bytes(url: str, jar: Path | None, timeout: int) -> tuple[bool, bytes, str]:
    if shutil.which("curl") is None:
        return _urllib_bytes(url, jar, timeout)
    cmd = ["curl", "-sS", "--http1.1", "-L", "-A", UA, "--max-time", str(timeout)]
    if jar is not None:
        cmd += ["-b", str(jar), "-c", str(jar)]
    cmd += ["-o", "-", url]
    rc, out, err = _run(cmd, timeout + 30)
    if rc != 0:
        return False, b"", err.strip().splitlines()[-1] if err.strip() else f"curl exit {rc}"
    return True, out, "ok"


def _urllib_bytes(url: str, jar: Path | None, timeout: int) -> tuple[bool, bytes, str]:
    """Fallback tanpa binary curl, dengan cookie jar yang sama."""
    import urllib.error
    import urllib.request

    opener = _urllib_opener(jar)
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with opener.open(req, timeout=timeout) as resp:
            return True, resp.read(), "ok"
    except urllib.error.HTTPError as exc:
        return False, b"", f"HTTP {exc.code}"
    except Exception as exc:  # noqa: BLE001
        return False, b"", f"{type(exc).__name__}: {exc}"


def _urllib_opener(jar: Path | None):
    """Opener dengan cookie jar - untuk flow token+session BPS."""
    import http.cookiejar
    import urllib.request

    if jar is None:
        return urllib.request.build_opener()
    cookie_jar = http.cookiejar.MozillaCookieJar(str(jar))
    try:
        cookie_jar.load(ignore_discard=True, ignore_expires=True)
    except FileNotFoundError:
        pass
    opener = urllib.request.build_opener(
        urllib.request.HTTPCookieProcessor(cookie_jar),
        _CookieSaver(cookie_jar),
    )
    return opener


class _CookieSaver(urllib.request.HTTPCookieProcessor):
    """Simpan cookie ke jar setelah setiap respons."""

    def __init__(self, cookie_jar):
        super().__init__(cookie_jar)
        self._jar = cookie_jar

    def http_response(self, request, response):
        super().http_response(request, response)
        try:
            self._jar.save(ignore_discard=True, ignore_expires=True)
        except OSError:
            pass
        return response


def repair_mojibake(text: str) -> str:
    """Pulihkan karakter UTF-8 yang rusak jadi latin-1 (`mÂ²` -> `m²`)."""
    try:
        return text.encode("latin-1").decode("utf-8")
    except (UnicodeEncodeError, UnicodeDecodeError):
        return text


def fetch_publication_token(page_url: str, jar: Path, timeout: int = 120) -> tuple[str | None, str]:
    """Ambil token download dari halaman publikasi. Token session-scoped."""
    ok, body, msg = _curl_bytes(page_url, jar, timeout)
    if not ok:
        return None, f"halaman publikasi gagal: {msg}"
    html = body.decode("utf-8", "replace")
    m = TOKEN_RE.search(html)
    if not m:
        return None, "token download tidak ditemukan di halaman publikasi"
    return m.group(1), "token ditemukan"


def download_publication_pdf(page_url: str, dest: Path, timeout: int = 600) -> tuple[bool, str]:
    """Unduh PDF publikasi BPS (token + cookie session).

    Returns (ok, message).
    """
    dest.parent.mkdir(parents=True, exist_ok=True)
    jar = dest.with_suffix(dest.suffix + ".cookies")
    token, msg = fetch_publication_token(page_url, jar, timeout=min(timeout, 180))
    if token is None:
        return False, msg

    url = f"https://webapi.bps.go.id/download.php?f={token}"
    cmd = [
        "curl", "-sS", "--http1.1", "-L", "-A", UA,
        "-b", str(jar), "-c", str(jar),
        "--max-time", str(timeout), "-o", str(dest.with_suffix(dest.suffix + ".part")), url,
    ]
    rc, _, err = _run(cmd, timeout + 60)
    part = dest.with_suffix(dest.suffix + ".part")
    if rc != 0 or not part.exists() or part.stat().st_size == 0:
        part.unlink(missing_ok=True)
        last = err.strip().splitlines()[-1] if err.strip() else f"curl exit {rc}"
        return False, f"unduhan PDF gagal: {last}"

    head = part.open("rb").read(5)
    if not head.startswith(b"%PDF"):
        body = part.read_text("utf-8", "replace")[:200]
        part.unlink(missing_ok=True)
        return False, f"respons bukan PDF: {body}"

    part.replace(dest)
    jar.unlink(missing_ok=True)
    return True, f"PDF terunduh ({dest.stat().st_size} bytes), token session-scoped"


def extract_payload(html: str) -> dict | None:
    """Ambil payload BPS dari halaman statistik-table.

    Halaman menyematkan payload sebagai SATU string JSON yang di-escape
    (`{\"datacontent\":{...},\"vervar\":[...]}`). Halaman lain juga punya
    rangkaian `{\"`, jadi ambil kandidat yang paling dekat sebelum marker
    `datacontent` dan bisa di-parse.
    """
    marker = html.find("datacontent")
    if marker == -1:
        return None
    for start in (i for i in range(len(html)) if html.startswith('{\\"', i) and i < marker):
        depth = 0
        end = None
        for i in range(start, len(html)):
            c = html[i]
            if c == "{":
                depth += 1
            elif c == "}":
                depth -= 1
                if depth == 0:
                    end = i + 1
                    break
        if not end:
            continue
        frag = html[start:end].encode().decode("unicode_escape")
        try:
            obj = json.loads(frag)
        except json.JSONDecodeError:
            continue
        if isinstance(obj, dict) and "datacontent" in obj:
            return obj
    return None


def build_table_payload(live: dict, table_id_encoded: str, source_url: str) -> dict:
    """Bentuk file raw Tabel Statistik BPS dari payload live.

    `source_url` adalah URL kanonik tabel (tanpa slug). `note` dipotong
    600 karakter dan karakter mojibake diperbaiki, supaya file hasil
    unduhan ulang identik byte dengan snapshot yang tersimpan.
    """
    var0 = (live.get("var") or [{}])[0]
    note = repair_mojibake(var0.get("note") or "")[:NOTE_MAX_CHARS]
    payload = {
        "source_url": source_url,
        "table_id_encoded": table_id_encoded,
        "table_id": None,
        "domain_code": None,
        "mfd": None,
        "satker": None,
        "last_update": live.get("last_update"),
        "title": var0.get("label"),
        "unit": var0.get("unit"),
        "subject": var0.get("subj"),
        "note": note,
        "vervar": live.get("vervar"),
        "tahun": live.get("tahun"),
        "turtahun": live.get("turtahun"),
        "turvar": live.get("turvar"),
        "listTahun": None,
        "datacontent": live.get("datacontent"),
    }
    return {k: payload[k] for k in TABLE_KEY_ORDER}


def download_table_json(table_url: str, dest: Path, table_id_encoded: str,
                        source_url: str, timeout: int = 180) -> tuple[bool, str]:
    """Unduh halaman statistik-table BPS lalu tulis payload sebagai JSON.

    Returns (ok, message).
    """
    dest.parent.mkdir(parents=True, exist_ok=True)
    ok, body, msg = _curl_bytes(table_url, None, timeout)
    if not ok:
        return False, f"halaman tabel gagal: {msg}"
    live = extract_payload(body.decode("utf-8", "replace"))
    if not live:
        return False, "payload datacontent tidak ditemukan di halaman"

    payload = build_table_payload(live, table_id_encoded, source_url)
    text = json.dumps(payload, indent=1, ensure_ascii=False)
    dest.write_text(text, encoding="utf-8")
    return True, f"payload ditulis ({dest.stat().st_size} bytes)"
