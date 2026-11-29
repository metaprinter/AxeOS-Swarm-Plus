# Swarm+ — AxeOS Swarm Dashboard Enhancer

**Swarm+** is a zero-install, 100% read-only JavaScript bookmarklet that upgrades the stock **AxeOS Swarm** (`/#/swarm`) page for **Bitaxe** and **NerdQAxe** fleets with real-time efficiency, thermal headroom, Wi-Fi/Stratum diagnostics, solo block odds, transparent hover tooltips, and a compact single-screen layout.

---

## Key Features

### 1. Compact Command Bar & Clean Layout
* **Single-Screen Density:** Moves the `Swarm` title into the top navigation bar, restyles the four summary cards to match the command bar, and hides the left sidebar, filter/view bar, bottom scan bar, and per-row action buttons (`Edit`, `Pause`, `Restart`, `Identify`, `Remove`).
* **On-Demand Control Restore:** Click **Show Controls** in the top-right corner of the Swarm+ bar at any time to restore all native AxeOS navigation and row action buttons.
* **Fleet Efficiency (`J/TH`):** Live aggregate power efficiency (`Total Watts ÷ Total TH/s`).
* **Energy & Thermal Output:** Displays daily power consumption (`kWh/d`), estimated daily electricity cost (`$/d` with an inline editable `$/kWh` input saved to `localStorage`), and heat output in `BTU/h` (`Watts × 3.412`).
* **Solo Block Lottery Odds:** Fetches live Bitcoin network difficulty from `mempool.space` to compare your fleet's highest `Best Diff` against current block difficulty and calculate annual solo block probability (`1 - e⁻λ`) and mean time to block (`once in every N years`).

### 2. Fleet Superlatives Grid (Best vs. Worst)
A 4×2 grid below the command bar ranks your active miners across four categories, with **Best** stacked directly above **Worst**:

| Category | Top (Best) | Bottom (Worst) | How It Is Scored |
| :--- | :--- | :--- | :--- |
| **Efficiency** | ⚡ **Best Eff** | 🐢 **Worst Eff** | `Power (W) ÷ Hashrate (TH/s)`. Ignores units booted within the last 3 minutes while still flagging settled miners hashing at `0 TH/s`. |
| **Session Luck** | 🍀 **Best Luck** | 🎲 **Worst Luck** | `Best Session Diff ÷ Expected Session Diff`, where `Expected = (Hashrate × Session Uptime) ÷ 2³²`. Excludes units with `< 1 hr` uptime. |
| **Cooling** | ❄️ **Best Cool** | 🔥 **Worst Cool** | `Thermal Margin % × Fan Headroom %` using whichever sensor (ASIC or VR) is closer to its limit. Skips `0%` fan headers (e.g., water-cooled pumps). |
| **Wi-Fi Signal** | 📶 **Best Signal** | 📡 **Worst Signal** | Wi-Fi RSSI in `dBm` (values closer to `0 dBm` indicate stronger signal). |

### 3. Interactive Hover Tooltips (Formulas & Deep Telemetry)
Swarm+ keeps the main table clutter-free by packing formulas and secondary hardware diagnostics into native hover tooltips across the dashboard:
* **Superlative Pill Formula Breakdowns:** Hovering over any of the **8 Best/Worst cards** displays the exact equation used to rank that metric alongside the miner's live inputs (such as expected vs. actual session diff over uptime, or peak sensor temperature vs. thermal limits and remaining fan headroom).
* **Per-Miner Hardware & Pool Diagnostics:** Hovering over any row's **Efficiency & Tuning** cell surfaces live board telemetry from `/api/system/info`:
  * **Core Voltage & Droop:** Set `Vcore` vs. actual measured `Vcore` (`mV`) and calculated millivolt droop.
  * **Input Power Rail:** Board input voltage (`V`) and current draw (`A`).
  * **Controller Memory:** Live **ESP32 Free Heap (`KB`)** to spot memory leaks before a board locks up.
  * **Active Pool:** Connected Stratum host URL and port.
* **Record & Control Hints:** Hovering over the `🏎️` icon identifies the fleet's **Highest Session Diff** holder, and hovering over the `$/kWh` pill highlights the editable electricity rate input.

### 4. Three Sortable Telemetry Columns & Row Highlights
Click any of the three added column headers (**Cooling**, **Efficiency & Tuning**, or **Connection**) to sort your fleet ascending or descending:

* **Cooling (placed next to `Temp`):**
  * Displays fan `RPM` and `Fan %` (rounded to 1 decimal place).
  * Flags high fan duty cycle: `⚠️ Fan High` (amber at `90%–99.4%`) and `🔥 Fan 100%` (red at `≥ 99.5%`).
  * Highlights elevated temperatures in both `Temp` and `Cooling`: amber warning at `≥ (overheat_temp - 5) °C` ASIC / `≥ 75 °C` VR, and red `🔥 Temp Out of Range` at `≥ overheat_temp` (default `70 °C`) ASIC / `≥ 85 °C` VR.
* **Efficiency & Tuning:**
  * Displays per-miner `J/TH`, `% share` of total swarm hashrate, clock frequency (`MHz`), actual core voltage (`mV`), `% of expected hashrate` (calculated from `expectedHashrate` or `frequency × smallCoreCount × asicCount`), and badges (`⚡Best J/TH`, `🏆Top Diff`).
* **Connection:**
  * Displays Wi-Fi RSSI (`dBm`), Stratum ping latency (`ms`), and share reject percentage (`%`).
  * Flags weak Wi-Fi (`⚠️ Weak` at `≤ -70 dBm`, `🔴 Weak` at `≤ -80 dBm`) and high pool latency (`⚠️ High Ping` at `≥ 200 ms`, `🔴 High Ping` at `≥ 400 ms`).
* **Record Row Highlights:**
  * Highlights the miner holding the fleet's all-time **Best Diff** (amber accent), the highest **Session Diff** (cyan accent + `🏎️` icon), or both simultaneously (purple accent).

---

## Installation

### Option A: Drag to Bookmarks Bar (Easiest)
1. Open the **[AxeOs Swarm+ Installer Page](https://metaprinter.github.io/AxeOS-Swarm-Plus/)**.
2. Drag the red **`AxeOS Swarm+`** button onto your browser's bookmarks bar.

### Option B: Manual Copy-Paste
1. Open **[AxeOS-Swarm-Plus.js](./AxeOS-Swarm-Plus.js)** (or the [raw file](https://raw.githubusercontent.com/metaprinter/AxeOS-Swarm-Plus/main/AxeOS-Swarm-Plus.js)).
2. Click the **Copy raw file** icon in the top-right corner of the code viewer.
3. Open your browser's **Bookmark Manager** (`Ctrl+Shift+O` / `Cmd+Option+B`) and create a new bookmark.
4. Name it **`AxeOS Swarm+`** and paste the copied code into the **URL** field.
