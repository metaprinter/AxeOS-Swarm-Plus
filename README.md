# AxeOS Swarm+ — Swarm Dashboard Enhancer

**AxeOS Swarm+** is a zero-install, 100% read-only JavaScript bookmarklet that upgrades
the stock **AxeOS Swarm** (`/#/swarm`) page with real-time efficiency, thermal headroom,
Wi-Fi/Stratum diagnostics, solo block odds, transparent hover tooltips, and a compact
single-screen layout.

It works completely standalone out of the box for any native **AxeOS** fleet (Bitaxe,
NerdQAxe, etc.) with no background scripts required. If you also run non-AxeOS miners
(**Canaan Avalon Nano 3S** or **Hammer Miner Thor P2**), an optional local Python bridge
(`swarm_bridge.py`) is included to display them in the same dashboard.

---

## Installation

### Option A: Drag to Bookmarks Bar (Easiest)
1. Open the **[AxeOS Swarm+ Installer Page](https://metaprinter.github.io/AxeOS-Swarm-Plus/)**.
2. Drag the red **AxeOS Swarm+** button onto your browser's bookmarks bar.

### Option B: Manual Copy-Paste
1. Open **[AxeOS-Swarm-Plus.js](./AxeOS-Swarm-Plus.js)** (or the
   [raw file](https://raw.githubusercontent.com/metaprinter/AxeOS-Swarm-Plus/main/AxeOS-Swarm-Plus.js)).
2. Click the **Copy raw file** icon in the top-right corner of the code viewer.
3. Open your browser's **Bookmark Manager** (`Ctrl+Shift+O` / `Cmd+Option+B`) and create
   a new bookmark.
4. Name it **AxeOS Swarm+** and paste the copied code into the **URL** field.

### Option C: Optional Add-On — Bridge Avalon & Thor Miners
*Skip this step if you only run native AxeOS miners (Bitaxe, NerdQAxe, etc.).*

1. Install the **AxeOS Swarm+** bookmarklet using **Option A** or **Option B** above.
2. Jump to **[6. Optional Add-On: Non-AxeOS Miner Bridge (`swarm_bridge.py`)](#6-optional-add-on-non-axeos-miner-bridge-swarm_bridgepy)**
   to run the local Python bridge and add your Avalon Nano 3S or Thor P2 miners via
   **`+ Bridge`**.
3. See **[Preview-SwarmPlusBridge.png](./Preview-SwarmPlusBridge.png)** for an example
   of native and bridged miners combined in one Swarm table.

---

## Key Features

### 1. Compact Command Bar & Clean Layout
* **Single-Screen Density:** Moves the `Swarm` title into the top navigation bar,
  restyles the four summary cards to match the command bar, and hides the left sidebar,
  filter/view bar, bottom scan bar, and per-row action buttons (`Edit`, `Pause`,
  `Restart`, `Identify`, `Remove`).
* **On-Demand Refresh & Control Restore:** Click **`↻`** to poll all miners on demand
  (the dashboard also auto-polls whenever the browser tab regains focus), or click
  **Show Controls** in the top-right corner of the AxeOS Swarm+ bar to restore native
  AxeOS navigation and row action buttons.
* **Fleet Efficiency (`J/TH`):** Live aggregate power efficiency (`Total Watts ÷ Total TH/s`).
* **Energy & Thermal Output:** Displays daily power consumption (`kWh/d`), estimated
  daily electricity cost (with an inline editable `/kWh` rate saved to `localStorage`),
  and heat output in `BTU/h` (`Watts × 3.412`).
* **Solo Block Lottery Odds:** Fetches live Bitcoin network difficulty from
  `mempool.space` to compare your fleet's highest `Best Diff` against current block
  difficulty and calculate annual solo block probability (`1 - e⁻λ`) and mean time to
  block (`once in every N years`).

### 2. Fleet Superlatives Grid (Best vs. Worst)
A 4×2 grid below the command bar ranks your active miners across four categories, with
**Best** stacked directly above **Worst**:

| Category | Top (Best) | Bottom (Worst) | How It Is Scored |
| :--- | :--- | :--- | :--- |
| **Efficiency** | ⚡ **Best Eff** | 🐢 **Worst Eff** | `Power (W) ÷ Hashrate (TH/s)`. Ignores units booted < 3 min ago; flags `0 TH/s` stalls. |
| **Session Luck** | 🍀 **Best Luck** | 🎲 **Worst Luck** | `Best Session Diff ÷ Expected Session Diff` (`(TH/s × Uptime) ÷ 2³²`). Needs `≥ 1 hr` uptime. |
| **Cooling** | ❄️ **Best Cool** | 🔥 **Worst Cool** | `Thermal Margin % × Fan Headroom %` using peak ASIC/VR sensor. Skips `0%` fan headers. |
| **Wi-Fi Signal** | 📶 **Best Signal** | 📡 **Worst Signal** | Wi-Fi RSSI in `dBm` (values closer to `0 dBm` indicate stronger signal). |

### 3. Interactive Hover Tooltips (Formulas & Deep Telemetry)
AxeOS Swarm+ keeps the main table clutter-free by packing formulas and secondary
hardware diagnostics into native hover tooltips across the dashboard:
* **Superlative Pill Formula Breakdowns:** Hovering over any of the **8 Best/Worst cards**
  displays the exact equation used to rank that metric alongside the miner's live inputs
  (such as expected vs. actual session diff over uptime, or peak sensor temperature vs.
  thermal limits and remaining fan headroom).
* **Share Reject & Hash Error Breakdowns:**
  * Hovering over **Rej %** shows accepted vs. rejected share counts, exact reject
    percentage (`0.000%`), pool rejection reasons (when reported), and how pool-side
    stale/network rejections differ from hardware errors.
  * Hovering over **err** under **Hashrate** explains ASIC die bit-flip errors and lists
    per-chip hardware error counters (`hashrateMonitor.asics`) when exposed by firmware
    (including 12-chip `C_00_01` counters on Avalon Nano 3S via `swarm_bridge.py`).
* **Per-Miner Hardware & Pool Diagnostics:** Hovering over any row's **Efficiency & Tuning**
  cell surfaces live board telemetry from `/api/system/info`:
  * **Core Voltage & Droop:** Set `Vcore` vs. actual measured `Vcore` (`mV`) and
    calculated millivolt droop.
  * **Input Power Rail:** Board DC input voltage (`V`) and estimated/measured input
    current draw (`A`).
  * **Controller Memory:** Live **ESP32 Free Heap (`KB`)** to spot memory leaks before a
    board locks up.
  * **Active Pool:** Connected Stratum host URL and port.
* **Record & Control Hints:** Hovering over the `🏎️` icon identifies the fleet's
  **Highest Session Diff** holder, and hovering over the `/kWh` pill highlights the
  editable electricity rate input.

### 4. Four Sortable Telemetry Columns & Row Highlights
Click any column header—native or added (**Rej %**, **Cooling**, **Efficiency & Tuning**,
**Connection**)—to sort all miners in the table together:

* **Rej % (placed next to `Shares`):**
  * Displays pool share rejection rate (`rejected ÷ (accepted + rejected) × 100`) above
    total rejected share count.
  * Highlights elevated reject rates in amber (`≥ 0.50%`) or red (`≥ 1.00%`).
* **Hashrate Sub-Line (`Error %`):**
  * Displays ASIC hardware error rate (`errorPercentage`) directly underneath each
    miner's hashrate when reported by the firmware (amber at `≥ 2.00%`, red at `≥ 5.00%`).
* **Cooling (placed next to `Temp`):**
  * Displays fan `RPM` and `Fan %` (rounded to 1 decimal place).
  * Flags high fan duty cycle: `⚠️ Fan High` (amber at `90%–99.4%`) and `🔥 Fan 100%`
    (red at `≥ 99.5%`).
  * Highlights elevated temperatures in both `Temp` and `Cooling`: amber warning at
    `≥ (overheat_temp - 5) °C` ASIC / `≥ 80 °C` VR, and red `🔥 Temp Out of Range` at
    `≥ overheat_temp` (default `70 °C`) ASIC / `≥ 90 °C` VR.
* **Efficiency & Tuning:**
  * Displays per-miner `J/TH`, `% share` of total swarm hashrate, clock frequency (`MHz`),
    actual core voltage (`mV`), `% of expected hashrate` (calculated from
    `expectedHashrate` or `frequency × smallCoreCount × asicCount`), and badges
    (`⚡Best J/TH`, `🏆Top Diff`).
* **Connection:**
  * Displays Wi-Fi RSSI (`dBm`) and Stratum ping latency (`ms`).
  * Flags weak Wi-Fi (`⚠️ Weak` at `≤ -70 dBm`, `🔴 Weak` at `≤ -80 dBm`) and high pool
    latency (`⚠️ High Ping` at `≥ 200 ms`, `🔴 High Ping` at `≥ 400 ms`).
* **Record Row Highlights:**
  * Highlights the miner holding the fleet's all-time **Best Diff** (amber accent), the
    highest **Session Diff** (cyan accent + `🏎️` icon), or both simultaneously (purple
    accent).

### 5. Live Milestone Celebrations (Confetti & Block Strobe)
AxeOS Swarm+ tracks each miner's all-time **Best Diff** from a page-load baseline
(preventing false triggers on initial load or after miner reboots) and celebrates live
milestones automatically:
* **New Best Share Confetti:** Whenever any miner beats its lifetime Best Diff on a poll
  cycle, a top banner announces the winning miner and difficulty while an HTML5
  `<canvas>` confetti shower rains across the dashboard for 4.5 seconds.
* **Bitcoin Block Found Strobe Alert:** If any miner submits a share with difficulty
  **≥ live Bitcoin network difficulty** (`mempool.space`) or increments a firmware
  `blockFound` counter, AxeOS Swarm+ triggers a **12-second full-screen strobe light
  overlay**, a centered **BITCOIN BLOCK FOUND!** banner naming the winning rig, and a
  heavy confetti shower. Click anywhere on the overlay or press `Esc` to dismiss it early.
* **Instant Preview Commands:** Open your browser's DevTools Console on the Swarm page
  and run `window.__spConfetti()` or `window.__spStrobe()` to test either celebration on
  demand.

### 6. Optional Add-On: Non-AxeOS Miner Bridge (`swarm_bridge.py`)
**You do not need `swarm_bridge.py` if you only run native AxeOS miners (Bitaxe,
NerdQAxe, etc.)—the bookmarklet works completely standalone.**

If you also want to monitor **Avalon** or **Thor** miners inside your AxeOS Swarm
dashboard, stock AxeOS validates plain IPv4 addresses without `:port` suffixes.
**AxeOS Swarm+** adds a **`+ Bridge`** button (stored in its own `sp_bridges` key so
native `SWARM_DATA` stays clean) paired with **[swarm_bridge.py](./swarm_bridge.py)**—a
zero-dependency **Python 3.7+** script that translates non-AxeOS miners into
AxeOS-compatible `/api/system/info` and `/api/system/asic` endpoints with CORS enabled:

* **Smart Device Dashboard Links (`webURL`):** Clicking a bridged miner's hostname opens
  its actual local LAN UI (`http://<ip>/#/dashboard` for Thor P2, `http://<ip>` for
  Avalon Nano 3S, or plain non-clickable text when `"url": ""` is set in `MINERS`)
  instead of the raw bridge JSON port.
* **Persistent All-Time Best Diffs (`best_diffs.json`):** Atomically tracks each
  bridged miner's lifetime high-water-mark `bestDiff` across reboots and bridge restarts
  while keeping `bestSessionDiff` on the live session counter (optional pre-seeding via
  `best_diffs.example.json` using raw numbers or SI strings like `"80.71G"`).
* **Deep Avalon Nano 3S Telemetry (`estats("all")`):** Queries `estats` with
  `"parameter": "all"` (with fallback to `estats`/`stats`) to compute dynamic
  `expectedHashrate` from `Freq`, chip count (`TA`), and `PLL0` core counts, expose real
  `DH` hardware error %, populate 12-chip `C_00_01` error counters
  (`hashrateMonitor.asics`) in the `err` hover tooltip, and report accurate `PS[2]` DC
  input rail voltage and calculated current.
* **Accurate Thor P2 Input Rail Telemetry:** Derives DC input current from
  `power / input_voltage` so the **Efficiency & Tuning** tooltip reflects the real 12 V
  input rail draw rather than low-voltage core rail amps.
* **Bridged ASIC Chip Legend:** Automatically appends deduplicated bridged chip entries
  (such as `AvalonNano3S (12x A3197S)` and `ThorP2 (2x BM1373)`) to the bottom Swarm
  legend in a single centered desktop row (stacked on mobile) with matching dot colors.
* **Offline Detection & Fast Recovery:** If a bridged endpoint goes offline, the entire
  row dims, displays `(Offline · retrying...)`, excludes stale numbers from fleet totals,
  and polls only offline bridged ports every 3.5 seconds so they recover automatically
  without adding load to native AxeOS devices.

> **Caution & Requirements:**
> * **Always-On Host Required:** `swarm_bridge.py` must run continuously on a computer
>   that stays awake on your local network (such as an old Mac Mini, Linux machine, or
>   Raspberry Pi). If that host goes to sleep or stops the script, bridged rows will
>   dim and show `(Offline · retrying...)`.
> * **Minimum Python Version:** Requires **Python 3.7+** (zero third-party `pip`
>   packages). Tested on macOS stock `/usr/bin/python3` (`3.9.x`). If installing fresh,
>   use a currently supported release (**Python 3.11+**).
> * **Command-Line Setup:** Installing and configuring the bridge requires editing a
>   Python configuration list and running commands from a terminal. Only attempt this
>   add-on if you are comfortable working on the command line.
> * **Tested Hardware & Firmware:** `swarm_bridge.py` has **only been tested with Canaan
>   Avalon Nano 3S (AvalonOS / CGMiner TCP `4028`) and Hammer Miner Thor P2
>   (`THOR OS v2.0.0` HTTP REST API)**. Other CGMiner-based miners may work partially
>   using `"type": "cgminer"`, but token layouts vary by firmware and are currently
>   untested.

For full step-by-step setup, optional `best_diffs.json` pre-seeding, verification
commands, background auto-start guides (`launchd` on macOS and `systemd` on Linux), and
the optional macOS menu bar controller (`SwarmBridgeMenu.app`), see
**[SWARM_BRIDGE.md](./SWARM_BRIDGE.md)**.

---

## Browser Compatibility

Tested in **Chrome**, **Firefox**, and **Safari**.

* **Safari Setup Note:** Safari blocks `javascript:` bookmarklets by default. To allow
  AxeOS Swarm+ to run in Safari:
  1. Open **Safari → Settings → Advanced** and check **Show features for web developers**.
  2. In the top macOS menu bar, open **Develop** and enable **Allow JavaScript from
     Smart Search Field**.

---

## Usage & Tips

1. Navigate to any **AxeOS Swarm** page on your local network (e.g.,
   `http://192.168.1.100/#/swarm`) and ensure **List View** is active.
2. Click the **AxeOS Swarm+** bookmark.
3. Click the **0.15 /kWh** rate pill in the command bar and press **Enter** to save
   your local electricity rate in your browser.
4. *(Optional)* Click **`+ Bridge`** in the command bar only if you are running
   `swarm_bridge.py` to import Avalon or Thor miners (see
   **[SWARM_BRIDGE.md](./SWARM_BRIDGE.md)**).
5. Hover over any **Best/Worst** superlative card to inspect the underlying formula and
   values, or hover over **Rej %**, **err**, and **Efficiency & Tuning** cells for share
   rejection details, per-chip ASIC error counters, Vcore droop, input rail voltage and
   current, ESP32 free heap, and Stratum pool details.
6. **Performance Tip:** Host the Swarm tab from a lower-load single-chip miner rather
   than a heavily overclocked multi-chip miner so the ESP32 web server has plenty of
   free socket headroom.
7. **Test Milestone Alerts:** Run `window.__spConfetti()` or `window.__spStrobe()` in
   your browser's DevTools Console to preview the Best Share confetti and Block Found
   strobe animations.

---

## Privacy & Security

* **100% Read-Only:** Only sends standard HTTP `GET` requests to `/api/system/info` on
  your local LAN IPs (plus any optional local `ip:port` bridge endpoints you add) and
  one `GET` request to `mempool.space` for current Bitcoin network difficulty. This
  bookmarklet never sends `POST`/`PATCH` configuration commands or triggers device
  actions.
* **No External Tracking:** No analytics, cookies, or third-party scripts; your custom
  electricity rate and optional bridged endpoints stay strictly in your browser's
  `localStorage`.
