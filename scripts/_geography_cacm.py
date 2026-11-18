"""Code-Anchored Candidate Matching (CACM) - pemetaan nama wilayah ke kode BPS.

CACM menggantikan pencocokan "normalize + dict last-wins" yang lama. Aturan inti:

1. Kode wilayah HANYA diambil dari registry kode BPS master v1 (514 kabupaten/kota).
   Tidak ada kode yang ditebak, tidak ada kode yang muncul dari sumber lain.
2. Alias label dari payload BPS (snapshot lebih baru) hanya boleh dipakai untuk
   kode yang sudah ada di registry. Kode di luar registry (mis. 26 kode Papua
   baru) tidak pernah menjadi kandidat - itu wilayah keputusan D1-e.
3. Tipe Kabupaten/Kota dipertahankan: key pencocokan adalah (tipe, token).
   "Bandung" (kabupaten 3204) dan "Kota Bandung" (kota 3273) tidak pernah
   dianggap wilayah yang sama.
4. Tidak ada last-wins. Lebih dari satu kandidat = ditolak (ambiguous).
5. Konflik provinsi: kode kandidat harus satu provinsi dengan provinsi sumber.
6. Label gabungan payload "X / Y" hanya bagian sebelum "/" yang boleh dipakai.
   Bagian belakang dicatat sebagai wilayah tanpa kode - tidak dipaksa.

Modul ini murni (tanpa Spark), supaya bisa diuji terpisah dari pipeline.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

TYPE_KAB = "KAB"
TYPE_KOTA = "KOTA"

LEGAL_TOKENS = frozenset({"DAERAH", "ISTIMEWA", "KHUSUS", "PEMERINTAH", "PROVINSI", "DI"})
CONNECTOR_TOKENS = frozenset({"DAN"})

NAME_PREFIXES = (
    ("PEMERINTAH PROVINSI ", None),
    ("DAERAH KHUSUS JAKARTA ", None),
    ("DAERAH ISTIMEWA ", None),
    ("DAERAH KHUSUS ", None),
    ("KABUPATEN ", TYPE_KAB),
    ("KAB. ", TYPE_KAB),
    ("KAB ", TYPE_KAB),
    ("KOTA ADM ", TYPE_KOTA),
    ("KOTA ", TYPE_KOTA),
)

TIER_TOKEN = 1
TIER_CONNECTOR = 2
TIER_COMPACT = 3

STATUS_MATCHED = "matched"
STATUS_UNRESOLVED = "unresolved_no_code"
STATUS_AMBIGUOUS = "ambiguous_candidate_rejected"
STATUS_CONFLICT = "cross_province_conflict_rejected"

# validation_status pada tabel dimensi Silver (kosakota yang sudah dipakai Silver).
DIM_STATUS = {
    STATUS_MATCHED: "name_matched_no_official_code",
    STATUS_UNRESOLVED: "unmatched_code",
    STATUS_AMBIGUOUS: "ambiguous_candidate_rejected",
    STATUS_CONFLICT: "cross_province_conflict_rejected",
}


def parse_name(name) -> tuple[str | None, str]:
    """Pecah label sumber menjadi (tipe, inti). Tipe None bila tanpa prefiks KAB/KOTA."""
    s = str(name).upper().strip()
    for prefix, tipe in NAME_PREFIXES:
        if s.startswith(prefix):
            return tipe, s[len(prefix):].strip()
    return None, s


def tokenize(text) -> tuple[str, ...]:
    """Token normal: huruf besar, tanpa tanda baca, KEPULAUAN -> KEP, token legal dibuang."""
    out: list[str] = []
    for tok in re.sub(r"[^A-Z0-9]+", " ", str(text).upper()).split():
        if tok == "KEPULAUAN":
            tok = "KEP"
        if tok in LEGAL_TOKENS:
            continue
        out.append(tok)
    return tuple(out)


def alias_type(label) -> str:
    """BPS mengodekan kota dengan prefiks 'Kota ', kabupaten tanpa prefiks."""
    return TYPE_KOTA if str(label).upper().strip().startswith("KOTA ") else TYPE_KAB


def tier_keys(tokens: tuple[str, ...]):
    """Tingkat pencocokan, dari paling ketat ke paling longgar.

    Ketiga tier selalu dihitung (walau tanpa konektor) supaya kunci tier sumber
    dan kunci tier alias sejajar - kalau tidak, 'PANGKAJENE KEPULAUAN' (sumber)
    tidak akan pernah bertemu 'Pangkajene dan Kepulauan' (alias).
    """
    yield TIER_TOKEN, tokens
    yield TIER_CONNECTOR, tuple(t for t in tokens if t not in CONNECTOR_TOKENS)
    yield TIER_COMPACT, ("".join(tokens),)


@dataclass(frozen=True)
class Alias:
    code: str
    tipe: str
    tokens: tuple[str, ...]
    label: str
    origin: str


@dataclass
class Match:
    code: str | None = None
    status: str = STATUS_UNRESOLVED
    reason: str = ""
    tier: int | None = None
    candidates: list[str] = field(default_factory=list)
    alias_label: str | None = None
    alias_origin: str | None = None

    @property
    def dim_status(self) -> str:
        return DIM_STATUS.get(self.status, self.status)


class Registry:
    """Registry kode wilayah + alias label, dengan index kandidat per (tipe, tier)."""

    def __init__(self, master_codes: dict[str, str], payload_labels: dict[str, str]):
        self.master = dict(master_codes)
        self.payload = {c: l for c, l in payload_labels.items() if c in self.master}
        self.aliases: dict[str, list[Alias]] = {}
        self.index: dict[tuple[str, int, tuple[str, ...]], set[str]] = {}
        self.alias_index: dict[tuple[str, int, tuple[str, ...]], list[Alias]] = {}
        self.type_conflicts: list[dict] = []
        self.pending_names: dict[str, str] = {}
        self.pending_index: dict[tuple[str, ...], list[tuple[str, str]]] = {}
        self._build()

    def _add_alias(self, alias: Alias) -> None:
        self.aliases.setdefault(alias.code, []).append(alias)
        for tier, key in tier_keys(alias.tokens):
            self.index.setdefault((alias.tipe, tier, key), set()).add(alias.code)
            self.alias_index.setdefault((alias.tipe, tier, key), []).append(alias)

    def _build(self) -> None:
        for code in sorted(self.master):
            master_label = self.master[code]
            master_tipe = alias_type(master_label)
            master_tokens = tokenize(parse_name(master_label)[1])
            payload_label = self.payload.get(code)
            if payload_label is None:
                self._add_alias(Alias(code, master_tipe, master_tokens, master_label, "master_v1"))
                continue
            head = payload_label
            if " / " in payload_label:
                head, tail = [p.strip() for p in payload_label.split(" / ", 1)]
                self.pending_names[code] = tail
                self.pending_index.setdefault(tokenize(parse_name(tail)[1]), []).append((code, tail))
            payload_tipe = alias_type(head)
            payload_tokens = tokenize(parse_name(head)[1])
            if payload_tipe != master_tipe:
                # Konflik tipe antara dua snapshot BPS: master v1 menulis label dengan
                # prefiks 'Kota ' untuk entitas yang payload tulis tanpa prefiks.
                # Alias master dibuang agar tidak melanggar aturan tipe; hanya alias
                # payload (snapshot lebih baru) yang boleh dipakai, dan hanya untuk
                # label sumber dengan tipe yang sama. Konflik dicatat untuk audit.
                self.type_conflicts.append({
                    "code": code,
                    "master_label": master_label,
                    "master_type": master_tipe,
                    "payload_label": payload_label,
                    "payload_type": payload_tipe,
                    "resolution": "master_alias_dropped_payload_alias_used",
                })
                self._add_alias(
                    Alias(code, payload_tipe, payload_tokens, head, "payload")
                )
                continue
            self._add_alias(Alias(code, master_tipe, master_tokens, master_label, "master_v1"))
            if head != master_label:
                self._add_alias(Alias(code, payload_tipe, payload_tokens, head, "payload"))

    def candidates(self, tipe: str | None, tokens: tuple[str, ...]):
        """(tier, kandidat) untuk tier pertama yang punya kandidat."""
        types = [tipe] if tipe else [TYPE_KAB, TYPE_KOTA]
        for tier, key in tier_keys(tokens):
            found: set[str] = set()
            for t in types:
                found |= self.index.get((t, tier, key), set())
            if found:
                return tier, sorted(found)
        return None, []

    def alias_for(self, code: str, tipe: str | None, tier: int, tokens: tuple[str, ...]):
        """Alias yang dipakai untuk sebuah kode pada tier tertentu."""
        for t, key in tier_keys(tokens):
            if t != tier:
                continue
            for at in ([tipe] if tipe else [TYPE_KAB, TYPE_KOTA]):
                for alias in self.alias_index.get((at, t, key), []):
                    if alias.code == code:
                        return alias
        return None


class ProvinceRegistry:
    """Registry label provinsi (master v1 + payload) tanpa pembedaan tipe."""

    def __init__(self, master_provinces: dict[str, str], payload_labels: dict[str, str]):
        self.master = dict(master_provinces)
        self.index: dict[tuple[int, tuple[str, ...]], set[str]] = {}
        self.alias_index: dict[tuple[int, tuple[str, ...]], list[tuple[str, str]]] = {}
        for code in sorted(self.master):
            labels = [(self.master[code], "master_v1")]
            pay = payload_labels.get(code + "00")
            if pay:
                labels.append((pay, "payload"))
            for label, origin in labels:
                tokens = tokenize(parse_name(label)[1])
                for tier, key in tier_keys(tokens):
                    self.index.setdefault((tier, key), set()).add(code)
                    self.alias_index.setdefault((tier, key), []).append((code, origin))

    def resolve(self, name) -> tuple[str | None, str, list[str]]:
        _, core = parse_name(name)
        tokens = tokenize(core)
        for tier, key in tier_keys(tokens):
            found = self.index.get((tier, key), set())
            if found:
                cands = sorted(found)
                if len(cands) == 1:
                    origins = sorted({o for c, o in self.alias_index.get((tier, key), []) if c == cands[0]})
                    return cands[0], f"tier{tier}:{origins[0] if origins else 'unknown'}", cands
                return None, f"ambiguous_province:{cands}", cands
        return None, "no_candidate", []


def match_regency(
    registry: Registry,
    source_name: str,
    province_code: str | None,
) -> Match:
    """Petakan satu label kabupaten/kota sumber ke kode wilayah."""
    tipe, core = parse_name(source_name)
    tokens = tokenize(core)
    tier, cands = registry.candidates(tipe, tokens)
    if not cands:
        reason = f"no_candidate:{core}"
        pending = registry.pending_index.get(tokens) or registry.pending_index.get(("".join(tokens),))
        if pending:
            detail = "; ".join(
                f"'{name}' digabung dalam payload BPS dengan kode {code}"
                for code, name in pending
            )
            reason += f"; pending_nama_di_payload: {detail}"
        return Match(
            code=None,
            status=STATUS_UNRESOLVED,
            reason=reason,
            candidates=[],
        )
    if len(cands) > 1:
        return Match(
            code=None,
            status=STATUS_AMBIGUOUS,
            reason=f"{len(cands)} kandidat: {','.join(cands)}",
            tier=tier,
            candidates=cands,
        )
    code = cands[0]
    if province_code is None:
        return Match(
            code=None,
            status=STATUS_UNRESOLVED,
            reason="provinsi_sumber_tidak_terpetakan: konsistensi provinsi tidak dapat diverifikasi",
            tier=tier,
            candidates=cands,
        )
    if code[:2] != province_code:
        return Match(
            code=None,
            status=STATUS_CONFLICT,
            reason=f"kandidat {code} (prov {code[:2]}) != provinsi sumber {province_code}",
            tier=tier,
            candidates=cands,
        )
    alias = registry.alias_for(code, tipe, tier, tokens)
    conflict = next((c for c in registry.type_conflicts if c["code"] == code), None)
    reason = f"tier{tier}:{alias.origin if alias else 'unknown'}"
    if conflict:
        reason += ":type_conflict_resolved_by_payload"
    return Match(
        code=code,
        status=STATUS_MATCHED,
        reason=reason,
        tier=tier,
        candidates=cands,
        alias_label=alias.label if alias else None,
        alias_origin=alias.origin if alias else None,
    )


def load_payload_labels(path: Path) -> dict[str, str]:
    """Label dari payload statistik BPS (snapshot 2026-11-05): kode -> label wilayah."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    out: dict[str, str] = {}
    for item in data.get("vervar", []):
        try:
            code = str(int(item["val"]))
        except (KeyError, TypeError, ValueError):
            continue
        label = re.sub(r"<[^>]+>", "", str(item.get("label", ""))).strip()
        if code and label:
            out[code] = label
    return out
