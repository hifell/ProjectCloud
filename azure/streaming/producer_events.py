"""Event Hubs HTTPS REST Producer untuk simulasi streaming IHMI (Aspek 4).

Mengirim event JSON berisi `event_time` (termasuk 1 late-arrival event)
ke Azure Event Hubs menggunakan SAS token (tanpa dependensi eksternal).

Contoh:
    python streaming/producer_events.py --namespace ehns-ihmi-projectcloud --hub eh-housing-events --key-name RootManageSharedAccessKey --key "<SAS_KEY>"
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import hmac
import json
import os
import time
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone


def build_sas_token(uri: str, key_name: str, key: str, ttl_seconds: int = 300) -> str:
    encoded_uri = urllib.parse.quote_plus(uri)
    expiry = str(int(time.time() + ttl_seconds))
    to_sign = f"{encoded_uri}\n{expiry}".encode("utf-8")
    signature = base64.b64encode(
        hmac.new(key.encode("utf-8"), to_sign, hashlib.sha256).digest()
    ).decode("utf-8")
    encoded_sig = urllib.parse.quote_plus(signature)
    return f"SharedAccessSignature sr={encoded_uri}&sig={encoded_sig}&se={expiry}&skn={key_name}"


def send_event(namespace: str, hub: str, key_name: str, key: str, payload: dict) -> int:
    resource_uri = f"https://{namespace}.servicebus.windows.net/{hub}"
    endpoint = f"{resource_uri}/messages?timeout=60&api-version=2014-01"
    token = build_sas_token(resource_uri, key_name, key)
    body = json.dumps(payload).encode("utf-8")

    req = urllib.request.Request(endpoint, data=body, method="POST")
    req.add_header("Authorization", token)
    req.add_header("Content-Type", "application/atom+xml;type=entry;charset=utf-8")

    with urllib.request.urlopen(req, timeout=20) as resp:
        return resp.status


def sample_events() -> list[dict]:
    now = datetime.now(timezone.utc)
    samples = [
        ("31", "DKI Jakarta", "Tipe_36", 124.5, 4, 0),
        ("32", "Jawa Barat", "Tipe_36", 118.2, 7, 0),
        ("21", "Kepulauan Riau", "Tipe_45", 115.8, 3, 0),
        ("35", "Jawa Timur", "Tipe_36", 119.4, 5, 0),
        ("31", "DKI Jakarta", "Tipe_45", 126.1, 2, 0),
        # Simulasi late-arrival event (event_time 30 detik lebih awal dari waktu kirim)
        ("32", "Jawa Barat", "Tipe_36", 118.9, 6, -30),
    ]
    events = []
    for idx, (pcode, pname, btype, pidx, units, offset_sec) in enumerate(samples, start=1):
        evt_time = (now + timedelta(seconds=offset_sec)).isoformat(timespec="seconds")
        events.append({
            "event_id": f"evt-{int(now.timestamp())}-{idx}",
            "event_time": evt_time,
            "province_code": pcode,
            "province_name": pname,
            "building_type": btype,
            "price_index_est": pidx,
            "units_sold": units,
            "source": "ihmi_stream_simulator",
        })
    return events


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--namespace", default=os.environ.get("IHMI_EH_NAMESPACE", "ehns-ihmi-projectcloud"))
    parser.add_argument("--hub", default=os.environ.get("IHMI_EH_NAME", "eh-housing-events"))
    parser.add_argument("--key-name", default=os.environ.get("IHMI_EH_KEY_NAME", "RootManageSharedAccessKey"))
    parser.add_argument("--key", default=os.environ.get("IHMI_EH_KEY", ""))
    args = parser.parse_args()

    if not args.key:
        raise SystemExit("Error: --key atau env IHMI_EH_KEY wajib diisi.")

    events = sample_events()
    for evt in events:
        status = send_event(args.namespace, args.hub, args.key_name, args.key, evt)
        print(f"Sent {evt['event_id']} ({evt['province_name']} | event_time={evt['event_time']}) -> HTTP {status}")
        time.sleep(0.5)


if __name__ == "__main__":
    main()
