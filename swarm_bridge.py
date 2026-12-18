#!/usr/bin/env python3
"""
AxeOS Swarm Bridge
Translates non-AxeOS miners into AxeOS-compatible /api/system/info and
/api/system/asic HTTP endpoints with CORS headers enabled:
  - Canaan Avalon Nano 3S (CGMiner TCP port 4028)
  - Hammer Miner Thor P2  (THOR OS v2 HTTP REST API)

Zero third-party dependencies — runs on stock Python 3 (macOS / Linux / Windows).
Persists all-time best share difficulty per miner in best_diffs.json next to
this script so bestDiff survives miner reboots and bridge restarts. Users can
optionally pre-seed historical highs using numeric values or SI strings (e.g.
"80.71G", "124.95 G", "1.25T") keyed by each miner's exact "name" in MINERS.
"""
from __future__ import annotations

import json
import os
import re
import socket
import threading
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

# --- CONFIGURATION -----------------------------------------------------------
# Edit MINERS with your own miner names, LAN IPs, local bridge ports, and types:
#   "cgminer" -> Canaan Avalon Nano 3S (CGMiner TCP API on port 4028)
#   "thor_v2" -> Hammer Miner Thor P2  (THOR OS v2 HTTP REST API)
# Optional "url" key overrides the dashboard link in AxeOS Swarm+ (set "" to disable):
#   "thor_v2" defaults to "http://<ip>/#/dashboard"
#   "cgminer" defaults to "http://<ip>"
MINERS = [
    {"name": "AvalonNano3S-1", "ip": "192.168.1.101", "port": 8001, "type": "cgminer"},
    {"name": "AvalonNano3S-2", "ip": "192.168.1.102", "port": 8002, "type": "cgminer"},
    {"name": "ThorP2",         "ip": "192.168.1.110", "port": 8003, "type": "thor_v2"},
]

POLL_INTERVAL = 5.0  # Seconds between background polls
BEST_DIFFS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "best_diffs.json")
# -----------------------------------------------------------------------------

CACHE = {}
CACHE_LOCK = threading.Lock()
BEST_DIFFS: dict[str, float] = {}
BEST_DIFFS_LOCK = threading.Lock()


def parse_diff_val(val) -> float:
    if val is None or isinstance(val, bool):
        return 0.0
    if isinstance(val, (int, float)):
        return float(val) if val > 0 else 0.0
    s = str(val).strip().replace(",", "")
    if not s:
        return 0.0
    m = re.match(r"^([0-9]+(?:\.[0-9]+)?)\s*([KMGTP])?$", s, re.I)
    if not m:
        return 0.0
    num = float(m.group(1))
    unit = (m.group(2) or "").upper()
    mult = {"": 1.0, "K": 1e3, "M": 1e6, "G": 1e9, "T": 1e12, "P": 1e15}[unit]
    return num * mult


def load_best_diffs() -> None:
    if not os.path.exists(BEST_DIFFS_FILE):
        return
    try:
        with open(BEST_DIFFS_FILE, "r", encoding="utf-8") as f:
            raw = json.load(f)
        if not isinstance(raw, dict):
            return
        with BEST_DIFFS_LOCK:
            for k, v in raw.items():
                parsed = parse_diff_val(v)
                if parsed > 0:
                    BEST_DIFFS[str(k)] = max(BEST_DIFFS.get(str(k), 0.0), parsed)
    except Exception:
        pass


def save_best_diffs(snapshot: dict[str, float]) -> None:
    tmp_path = BEST_DIFFS_FILE + ".tmp"
    try:
        with open(tmp_path, "w", encoding="utf-8") as f:
            json.dump(snapshot, f, indent=2, sort_keys=True)
            f.write("\n")
        os.replace(tmp_path, BEST_DIFFS_FILE)
    except Exception:
        try:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
        except OSError:
            pass


def update_best_diff(name: str, live_val: float) -> float:
    live = float(live_val) if live_val and live_val > 0 else 0.0
    snapshot = None
    with BEST_DIFFS_LOCK:
        prev = BEST_DIFFS.get(name, 0.0)
        if live > prev:
            BEST_DIFFS[name] = live
            snapshot = dict(BEST_DIFFS)
            best = live
        else:
            best = max(prev, live)
    if snapshot is not None:
        save_best_diffs(snapshot)
    return best


def build_web_url(miner: dict) -> str:
    if "url" in miner:
        return str(miner["url"] or "").strip()
    ip = str(miner.get("ip") or "").strip()
    if not ip:
        return ""
    if miner.get("type") == "thor_v2":
        return f"http://{ip}/#/dashboard"
    return f"http://{ip}"


def fmt_diff(val: float) -> str:
    if val >= 1e15:
        return f"{val / 1e15:.2f} P"
    if val >= 1e12:
        return f"{val / 1e12:.2f} T"
    if val >= 1e9:
        return f"{val / 1e9:.2f} G"
    if val >= 1e6:
        return f"{val / 1e6:.2f} M"
    if val >= 1e3:
        return f"{val / 1e3:.2f} K"
    return str(int(val))


def http_get_json(url: str, timeout: float = 2.5) -> dict:
    req = urllib.request.Request(url, headers={"Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8", errors="ignore"))


def cgminer_cmd(ip: str, command: str, port: int = 4028, timeout: float = 2.0, parameter: str | None = None) -> dict:
    req: dict = {"command": command}
    if parameter is not None:
        req["parameter"] = parameter
    payload = json.dumps(req).encode("utf-8")
    with socket.create_connection((ip, port), timeout=timeout) as sock:
        sock.sendall(payload)
        chunks = []
        while True:
            data = sock.recv(4096)
            if not data:
                break
            chunks.append(data)
    raw = b"".join(chunks).rstrip(b"\x00").decode("utf-8", errors="ignore")
    raw = re.sub(r"[\x00-\x1f]+", " ", raw)
    return json.loads(raw)


def parse_bracket_tokens(mm_str: str) -> dict:
    return dict(re.findall(r"([A-Za-z0-9_]+)\[([^\]]*)\]", mm_str))


def _first_float(d: dict, *keys) -> float:
    for k in keys:
        v = d.get(k)
        if v is not None and str(v).strip() != "":
            try:
                num = float(str(v).replace("%", "").strip())
                if num != 0:
                    return num
            except ValueError:
                pass
    return 0.0


def poll_avalon(miner: dict) -> dict | None:
    ip = miner["ip"]
    t0 = time.monotonic()
    try:
        summary_res = cgminer_cmd(ip, "summary")
        try:
            estats_res = cgminer_cmd(ip, "estats", parameter="all")
        except Exception:
            estats_res = cgminer_cmd(ip, "estats")
        pools_res = cgminer_cmd(ip, "pools")
        ver_res = cgminer_cmd(ip, "version")
    except Exception:
        return None
    rtt_ms = round((time.monotonic() - t0) * 1000 / 4, 1)

    summary = (summary_res.get("SUMMARY") or [{}])[0]
    ver = (ver_res.get("VERSION") or [{}])[0]
    pools = pools_res.get("POOLS") or []

    stats_list = estats_res.get("STATS") or estats_res.get("ESTATS") or []
    if not stats_list:
        for fallback_cmd in ("estats", "stats"):
            try:
                stats_res = cgminer_cmd(ip, fallback_cmd)
                stats_list = stats_res.get("STATS") or stats_res.get("ESTATS") or []
                if stats_list:
                    break
            except Exception:
                pass

    mm_raw = ""
    for entry in stats_list:
        if not isinstance(entry, dict):
            continue
        for k, v in entry.items():
            if isinstance(v, str) and "[" in v and "]" in v:
                mm_raw = v
                break
        if mm_raw:
            break
    tokens = parse_bracket_tokens(mm_raw)

    ghs = _first_float(tokens, "GHSmm", "GHSav") or _first_float(summary, "GHS av", "GHS 5s")
    if ghs == 0:
        mhs = _first_float(summary, "MHS av", "MHS 5s")
        ghs = mhs / 1000.0 if mhs > 0 else 0.0

    power_w = _first_float(tokens, "WALLPOWER", "POUT", "Power")
    vin_mv = 28000
    current_ma = 0
    if "PS" in tokens:
        ps = [int(x) for x in tokens["PS"].split() if x.lstrip("-").isdigit()]
        if power_w == 0:
            for idx in (6, 4, 5):
                if len(ps) > idx and ps[idx] > 0:
                    power_w = float(ps[idx])
                    break
        if len(ps) > 2 and 10000 <= ps[2] <= 60000:
            vin_mv = ps[2]
        elif len(ps) >= 2 and ps[1] > 0:
            vin_mv = ps[1] * 10
        if power_w > 0 and vin_mv > 0:
            current_ma = round((power_w / (vin_mv / 1000.0)) * 1000)

    temp_chip = round(_first_float(tokens, "TMax", "Temp", "MTavg") or _first_float(summary, "Temperature"), 1)
    temp_exhaust = round(_first_float(tokens, "OTemp", "TAvg", "ITemp"), 1)
    fan_rpm = int(_first_float(tokens, "Fan1", "Fan", "Fan2"))
    fan_pct = round(_first_float(tokens, "FanR", "FanPct"), 1)
    if fan_pct == 0 and fan_rpm > 0:
        fan_pct = round(min(100.0, fan_rpm / 55.0), 1)

    freq_raw = _first_float(tokens, "Freq", "SYSTEMSTATU")
    freq = int(freq_raw)
    chip_count = int(_first_float(tokens, "TA", "CHIPS", "Chips", "ASIC")) or 12
    core_model = str(tokens.get("Core") or "A3197S").strip()

    fw_raw = str(ver.get("LVERSION") or ver.get("CGMiner") or tokens.get("Ver") or "Nano3S")
    fw_ver = fw_raw if fw_raw.startswith("v") else f"v{fw_raw}"

    expected_ghs = 6000.0
    if freq_raw > 0 and chip_count > 0:
        pll_vals = [int(x) for x in tokens.get("PLL0", "").split() if x.isdigit()]
        total_cores = sum(pll_vals) if pll_vals else 0
        if total_cores >= chip_count:
            expected_ghs = round(freq_raw * total_cores * 8 / 1000.0, 2)
        elif "A3197S" in core_model.upper() or "NANO3S" in fw_raw.upper():
            expected_ghs = round(freq_raw * chip_count * 1216 / 1000.0, 2)

    err_pct = _first_float(tokens, "DH", "DHspd") or float(summary.get("Device Hardware%") or 0.0)
    c_err = [int(x) for x in tokens.get("C_00_01", "").split() if x.lstrip("-").isdigit()]

    accepted = int(summary.get("Accepted") or 0)
    rejected = int(summary.get("Rejected") or 0)
    best_session = _first_float(summary, "Best Share", "BestShare")
    best_overall = update_best_diff(miner["name"], best_session)
    uptime_sec = int(summary.get("Elapsed") or 0)

    active_pool = next((p for p in pools if p.get("Status") == "Alive"), pools[0] if pools else {})
    raw_url = re.sub(r"^stratum\+tcp://", "", active_pool.get("URL", ""))
    if ":" in raw_url:
        stratum_host, port_str = raw_url.rsplit(":", 1)
        stratum_port = int(port_str) if port_str.isdigit() else 3333
    else:
        stratum_host, stratum_port = raw_url, 3333
    stratum_diff = int(float(active_pool.get("Diff") or 0))

    payload = {
        "hostname": miner["name"],
        "webURL": build_web_url(miner),
        "deviceModel": "AvalonNano3S",
        "boardVersion": "AvalonNano3S",
        "ASICModel": core_model,
        "asicCount": chip_count,
        "hashRate": round(ghs, 2),
        "expectedHashrate": expected_ghs,
        "power": round(power_w, 1),
        "voltage": vin_mv,
        "current": current_ma,
        "coreVoltage": 0,
        "coreVoltageActual": 0,
        "frequency": freq,
        "temp": temp_chip,
        "temp2": temp_exhaust,
        "vrTemp": 0,
        "overheat_temp": 105,
        "fanrpm": fan_rpm,
        "fanspeed": fan_pct,
        "bestDiff": fmt_diff(best_overall),
        "bestSessionDiff": fmt_diff(best_session),
        "sharesAccepted": accepted,
        "sharesRejected": rejected,
        "errorPercentage": round(err_pct, 3),
        "stratumDiff": stratum_diff,
        "stratumURL": stratum_host,
        "stratumPort": stratum_port,
        "uptimeSeconds": uptime_sec,
        "version": fw_ver,
        "responseTime": rtt_ms,
    }
    if c_err:
        payload["hashrateMonitor"] = {"asics": [{"errorCount": cnt} for cnt in c_err]}
    return payload


def _to_mv(val) -> int:
    v = float(val or 0)
    if v <= 0:
        return 0
    if v < 10:
        return round(v * 1000)
    if v < 500:
        return round(v * 10)
    return round(v)


def poll_thor_v2(miner: dict) -> dict | None:
    ip = miner["ip"]
    t0 = time.monotonic()
    try:
        m_res = http_get_json(f"http://{ip}/v2/miner/status")
    except Exception:
        return None
    rtt_ms = round((time.monotonic() - t0) * 1000, 1)

    d_info, d_stat = {}, {}
    try:
        d_info = http_get_json(f"http://{ip}/v2/device/info").get("data") or {}
    except Exception:
        pass
    try:
        d_stat = http_get_json(f"http://{ip}/v2/device/status").get("data") or {}
    except Exception:
        pass

    st = m_res.get("data") or m_res
    ghs = float(st.get("current_hashrate") or 0) / 1e9
    chips = int(d_info.get("detected_chips_count") or st.get("chips_per_domain") or 2)
    freq = int(st.get("frequency") or 0)
    exp_ghs = round(freq * 13.89, 2) if freq > 0 else 10000.0

    raw_model = str(d_info.get("device_model") or d_info.get("model") or "").strip()
    if not raw_model or ("thor" in raw_model.lower() and "p2" in raw_model.lower()):
        model_name = "ThorP2"
    else:
        model_name = raw_model

    rej_reasons = []
    for key, label in (
        ("stale_share_errors", "Stale"),
        ("duplicate_share_errors", "Duplicate"),
        ("low_diff_errors", "Low diff"),
    ):
        cnt = int(st.get(key) or 0)
        if cnt > 0:
            rej_reasons.append({"message": label, "count": cnt})

    raw_rssi = d_stat.get("wifi_rssi")
    rssi = int(raw_rssi) if raw_rssi is not None and int(raw_rssi) < 0 else None

    raw_ver = str(d_info.get("firmware_version") or "2.0.0").split()[0]
    fw_ver = raw_ver if raw_ver.startswith("v") else f"v{raw_ver}"

    best_session = float(st.get("bestSessionDiff") or 0)
    best_reported = max(float(st.get("bestDiff") or 0), best_session)
    best_overall = update_best_diff(miner["name"], best_reported)

    power_w = round(float(st.get("power_consumption") or 0), 1)
    vin_mv = round(float(st.get("input_voltage") or 0) * 1000)
    input_ma = round((power_w / (vin_mv / 1000.0)) * 1000) if power_w > 0 and vin_mv > 0 else 0

    payload = {
        "hostname": miner["name"],
        "webURL": build_web_url(miner),
        "deviceModel": model_name,
        "boardVersion": model_name,
        "ASICModel": d_info.get("chip_type") or "BM1373",
        "asicCount": chips,
        "hashRate": round(ghs, 2),
        "expectedHashrate": exp_ghs,
        "power": power_w,
        "voltage": vin_mv,
        "current": input_ma,
        "coreVoltage": _to_mv(st.get("coreVoltage")),
        "coreVoltageActual": _to_mv(st.get("core_voltage_actual")),
        "frequency": freq,
        "temp": round(float(st.get("temp_board") or 0), 1),
        "temp2": round(float(st.get("temp_board_1") or 0), 1),
        "vrTemp": round(float(st.get("temp_vcore") or 0), 1),
        "overheat_temp": 75,
        "fanrpm": int(st.get("fan_speed_rpm") or 0),
        "fanspeed": round(float(st.get("fan_target_speed") or 0), 1),
        "bestDiff": fmt_diff(best_overall),
        "bestSessionDiff": fmt_diff(best_session),
        "sharesAccepted": int(st.get("shares_accepted") or 0),
        "sharesRejected": int(st.get("shares_rejected") or 0),
        "sharesRejectedReasons": rej_reasons,
        "errorPercentage": float(st.get("hwRate") or 0),
        "stratumDiff": int(st.get("stratumDiff") or 0),
        "stratumURL": st.get("pool_url") or "",
        "stratumPort": int(st.get("pool_port") or 3333),
        "uptimeSeconds": int(d_stat.get("uptime_seconds") or 0),
        "freeHeap": int(d_stat.get("free_heap_bytes") or 0),
        "version": fw_ver,
        "responseTime": rtt_ms,
    }
    if rssi is not None:
        payload["wifiRSSI"] = rssi
    return payload


def poller_loop():
    while True:
        for miner in MINERS:
            fn = poll_thor_v2 if miner.get("type") == "thor_v2" else poll_avalon
            data = fn(miner)
            with CACHE_LOCK:
                CACHE[miner["port"]] = data
            time.sleep(0.15)
        time.sleep(POLL_INTERVAL)


def make_handler(port: int, miner_name: str):
    class SwarmShimHandler(BaseHTTPRequestHandler):
        def _send_cors(self, status: int, body: bytes):
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Methods", "GET, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "*")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_OPTIONS(self):
            self._send_cors(204, b"")

        def do_GET(self):
            if self.path.startswith("/api/system/info"):
                with CACHE_LOCK:
                    data = CACHE.get(port)
                if data is None:
                    self._send_cors(503, b'{"error":"miner offline"}')
                else:
                    self._send_cors(200, json.dumps(data).encode("utf-8"))
            elif self.path.startswith("/api/system/asic"):
                with CACHE_LOCK:
                    data = CACHE.get(port) or {}
                body = json.dumps({
                    "deviceModel": data.get("deviceModel", miner_name),
                    "ASICModel": data.get("ASICModel", miner_name),
                    "asicCount": data.get("asicCount", 1),
                }).encode("utf-8")
                self._send_cors(200, body)
            else:
                self._send_cors(404, b'{"error":"not found"}')

        def log_message(self, format, *args):
            pass

    return SwarmShimHandler


def get_lan_ip() -> str:
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("192.168.1.1", 80))
            return s.getsockname()[0]
    except Exception:
        return "127.0.0.1"


if __name__ == "__main__":
    load_best_diffs()
    threading.Thread(target=poller_loop, daemon=True).start()
    lan_ip = get_lan_ip()
    print("AxeOS Swarm Bridge running. Add these addresses via + Bridge in AxeOS Swarm+:")
    for m in MINERS:
        server = ThreadingHTTPServer(("0.0.0.0", m["port"]), make_handler(m["port"], m["name"]))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        print(f"  {m['name']} ({m['ip']})  ->  {lan_ip}:{m['port']}")
    try:
        while True:
            time.sleep(3600)
    except KeyboardInterrupt:
        print("\nStopped.")
