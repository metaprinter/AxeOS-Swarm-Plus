# AxeOS Swarm Bridge (`swarm_bridge.py`) Setup Guide

**[swarm_bridge.py](./swarm_bridge.py)** is an optional companion script for
**[AxeOS Swarm+](./README.md)** that lets you view non-AxeOS miners inside your AxeOS
Swarm table alongside native Bitaxe and NerdQAxe devices.

> **Before You Start — Read This First:**
> * **Strictly Optional:** You do **not** need `swarm_bridge.py` if you only run native
>   AxeOS miners. **AxeOS Swarm+** works completely standalone in the browser.
> * **Requires an Always-On Host:** The bridge runs as a local HTTP server on a computer
>   on your network (such as an old Mac Mini, Linux server, or Raspberry Pi). That
>   machine must stay powered on and awake—if it sleeps or stops the script, bridged
>   miners will appear dimmed and marked `(Offline · retrying...)`.
> * **Minimum Python Version:** Requires **Python 3.7+** (uses only the Python standard
>   library—zero `pip` packages). Tested on macOS stock `/usr/bin/python3` (`3.9.x`).
>   If installing Python fresh, use a currently supported release (**Python 3.11+**).
> * **Command-Line Comfort Required:** Setup involves editing a Python configuration
>   file and running commands in a terminal.
> * **Tested Compatibility:** Only tested with **Canaan Avalon Nano 3S** (`AvalonOS` /
>   CGMiner TCP port `4028`) and **Hammer Miner Thor P2** (`THOR OS v2.0.0` HTTP REST
>   API).

---

## How It Works

1. A background thread polls each miner in your `MINERS` configuration every 5 seconds
   (`POLL_INTERVAL`).
   * `"cgminer"` targets are queried over TCP port `4028` (`summary`, `estats` with
     `"parameter": "all"` for per-chip telemetry with safe fallback to `estats`/`stats`,
     `pools`, and `version`).
   * `"thor_v2"` targets are queried over HTTP (`/v2/miner/status`, `/v2/device/info`,
     `/v2/device/status`).
2. `swarm_bridge.py` normalizes hashrate (`GH/s`), dynamic expected hashrate
   (`Freq × total_cores × 8 ÷ 1000` on Nano 3S / `Freq × 13.89` on Thor P2), power
   (`W`), DC input rail voltage (`mV`) and estimated input current (`mA`), temperatures
   (`°C`), fan speeds (`RPM` and `%`), share counts, `DH` error % and per-chip
   `C_00_01` counters (`hashrateMonitor.asics`), ASIC chip metadata (`AvalonNano3S` /
   `12x A3197S` and `ThorP2` / `2x BM1373`), device dashboard URL (`webURL`), and
   network latency into AxeOS's `/api/system/info` and `/api/system/asic` JSON format.
3. Because stock Avalon Nano 3S CGMiner endpoints only expose the current session's
   `Best Share`, `swarm_bridge.py` persists each miner's all-time high share
   difficulty locally in **`best_diffs.json`** (atomic writes next to the script) so
   `bestDiff` survives miner reboots and bridge restarts while `bestSessionDiff` tracks
   the live run.
4. Each configured miner is served on its own local port (`8001`, `8002`, etc.) with
   `Access-Control-Allow-Origin: *` headers so any browser on your LAN can fetch
   telemetry directly.

---

## Step 1: Install the Bookmarklet & Download `swarm_bridge.py`

Before setting up the bridge, make sure you have already added the **AxeOS Swarm+**
bookmarklet to your browser (see **[Installation in README.md](./README.md#installation)**).

Next, log into your always-on host machine, open a terminal, and confirm **Python 3.7+**
is installed (no third-party `pip` packages are needed—the script uses only the Python
standard library):

~~~bash
python3 --version
mkdir -p ~/swarm-bridge
curl -fsSL https://raw.githubusercontent.com/metaprinter/AxeOS-Swarm-Plus/main/swarm_bridge.py -o ~/swarm-bridge/swarm_bridge.py
~~~

---

## Step 2: Configure Your Miners

`swarm_bridge.py` ships with three generic placeholder entries as examples. **Add or
remove as many miners as you own** by copying and pasting additional lines—or
deleting the unused placeholder rows—inside the `MINERS` list (just make sure every
entry ends with a comma and uses a unique `port` number).

Open `~/swarm-bridge/swarm_bridge.py` in your preferred terminal editor
(`nano ~/swarm-bridge/swarm_bridge.py`) and edit `MINERS` near the top of the file:

~~~python
# Add, duplicate, or delete rows below to match the exact number of miners you run.
# Each miner needs a unique "port" (8001, 8002, 8003, 8004, ...).
MINERS = [
    {"name": "AvalonNano3S-1", "ip": "192.168.1.101", "port": 8001, "type": "cgminer"},
    {"name": "AvalonNano3S-2", "ip": "192.168.1.102", "port": 8002, "type": "cgminer", "url": ""},
    {"name": "ThorP2",         "ip": "192.168.1.110", "port": 8003, "type": "thor_v2"},
]
~~~

* **`name`:** The hostname displayed in the AxeOS Swarm table, Best/Worst superlative
  pills, and milestone alerts.
* **`ip`:** The miner's local LAN IP address (assign DHCP reservations on your router
  so these IPs do not change).
* **`port`:** A unique unused TCP port on your bridge host (`8001`, `8002`, `8003`,
  `8004`, etc.). Increment by 1 for each additional miner you paste in.
* **`type`:** Use `"cgminer"` for Canaan Avalon Nano 3S (`AvalonOS`) or `"thor_v2"` for
  Hammer Miner Thor P2 (`THOR OS v2`).
* **`url` *(optional)*:** Controls where clicking the miner's hostname in AxeOS Swarm+
  opens:
  * If omitted on `"thor_v2"`, defaults to `http://<ip>/#/dashboard`.
  * If omitted on `"cgminer"`, defaults to `http://<ip>`.
  * Set `"url": ""` (as shown on `AvalonNano3S-2` above) to disable the hyperlink and
    render the hostname as plain text—useful for Avalon Nano 3S units managed via the
    mobile app.
  * Set `"url": "http://192.168.1.172/#/dashboard"` to specify any custom URL.

Save and exit (`Ctrl + O`, `Enter`, `Ctrl + X` in `nano`).

### Optional: Pre-Seed All-Time Best Diffs (`best_diffs.json`)

Canaan's Avalon Nano 3S firmware only reports the current session's `Best Share` over
port `4028` (it resets on reboot). `swarm_bridge.py` automatically creates and updates
`~/swarm-bridge/best_diffs.json` as new shares come in—so this step is **optional**.

If you already know your historical all-time highs (for example, from Hashlink or a
previous dashboard), pre-seed `~/swarm-bridge/best_diffs.json` before starting the
bridge (see **[best_diffs.example.json](./best_diffs.example.json)**). Keys must match
each miner's exact, case-sensitive `"name"` in `MINERS`, and values accept either raw
numbers or SI strings (e.g., `"80.71G"`, `"124.95 G"`, `"1.25T"`):

~~~bash
cat << 'EOF' > ~/swarm-bridge/best_diffs.json
{
  "AvalonNano3S-1": "80.71G",
  "AvalonNano3S-2": "34.18G",
  "ThorP2": "1.72G"
}
EOF
~~~

Once running, `swarm_bridge.py` only ever raises saved values—it will never overwrite
a higher record with a lower session diff. Restart the bridge after any manual edit to
`best_diffs.json`. *(Keep `best_diffs.json` local—it is listed in `.gitignore` so
personal records are not committed.)*

---

## Step 3: Start & Verify the Bridge

Run the script in the foreground first to confirm it connects to every miner:

~~~bash
python3 ~/swarm-bridge/swarm_bridge.py
~~~

The script will print your host machine's LAN IP paired with each miner's bridge port:

~~~text
AxeOS Swarm Bridge running. Add these addresses via + Bridge in AxeOS Swarm+:
  AvalonNano3S-1 (192.168.1.101)  ->  192.168.1.50:8001
  AvalonNano3S-2 (192.168.1.102)  ->  192.168.1.50:8002
  ThorP2 (192.168.1.110)          ->  192.168.1.50:8003
~~~

Open a second terminal tab and verify that the translated JSON endpoint responds
cleanly:

~~~bash
curl -s http://127.0.0.1:8001/api/system/info | python3 -m json.tool
~~~

Or check every configured port at once (Python 3.7+ compatible):

~~~bash
for port in 8001 8002 8003; do
  echo "=== :$port ==="
  curl -s "http://127.0.0.1:$port/api/system/info" | python3 -c '
import json, sys
d = json.load(sys.stdin)
chips = len((d.get("hashrateMonitor") or {}).get("asics") or [])
h, bd, bs = d.get("hostname"), d.get("bestDiff"), d.get("bestSessionDiff")
exp, err = d.get("expectedHashrate"), d.get("errorPercentage")
v, c, u = d.get("voltage"), d.get("current"), d.get("webURL")
print(f"{h} | best={bd} / sess={bs} | exp={exp} GH/s | err={err}% ({chips} chips) | rail={v}mV @ {c}mA | url={u}")
'
done
~~~

If you see JSON containing `"hostname"`, `"webURL"`, `"bestDiff"`, `"bestSessionDiff"`,
`"expectedHashrate"`, `"hashRate"`, `"power"`, and `"temp"`, the bridge is working.

---

## Step 4: Add Bridged Miners in AxeOS Swarm+

1. Open your **AxeOS Swarm** page (`http://YOUR-AXEOS-IP/#/swarm`) and click the
   **AxeOS Swarm+** bookmark you installed in Step 1.
2. Click `+ Bridge` in the top-right command bar near **Show Controls**.
3. Paste one or more comma-separated `host-ip:port` addresses printed in Step 3 (for
   example, `192.168.1.50:8001, 192.168.1.50:8002, 192.168.1.50:8003`) and click **OK**.
4. Bridged rows appear in the table with right-aligned status dots, link directly to
   each miner's LAN dashboard (`webURL`, or render as plain text if `"url": ""`),
   stack persistent all-time `bestDiff` above live `bestSessionDiff`, display per-chip
   ASIC error counts on hover (`err %`), show dynamic `% exp` and accurate DC input
   rail readings (`Efficiency & Tuning` tooltip), fold into the top summary cards and
   Best/Worst pills, add their ASIC chip types to the footer legend, and sort alongside
   native AxeOS miners. Click the `✕` next to a bridged address at any time to remove it.
5. If the bridge stops, offline bridged rows automatically dim across every column,
   show `(Offline · retrying...)`, drop out of live fleet totals, and fast-retry every
   3.5 seconds in the background so they snap back immediately once the bridge returns.

*(Note: Bridged addresses are stored under a separate `sp_bridges` key in your
browser's `localStorage` so AxeOS's native `SWARM_DATA` list is never modified.)*

---

## Step 5: Keep the Bridge Running in the Background

Once foreground testing succeeds, stop the test process (`Ctrl + C`) and register
`swarm_bridge.py` as a background service so it survives closing your terminal and
restarts automatically on reboot.

### Option A: macOS (`launchd`)

1. Prevent your Mac from sleeping while plugged in (**System Settings → Energy** or
   **Displays → Advanced → Prevent automatic sleeping when the display is off**).
2. Generate the user `LaunchAgent` plist (with `ThrottleInterval` set to `1` second for
   fast manual restarts) and load the background service:

~~~bash
mkdir -p ~/Library/LaunchAgents
python3 -c 'import os, plistlib; h = os.path.expanduser("~"); plistlib.dump({"Label": "com.local.swarm-bridge", "ProgramArguments": ["/usr/bin/python3", f"{h}/swarm-bridge/swarm_bridge.py"], "RunAtLoad": True, "KeepAlive": True, "ThrottleInterval": 1}, open(f"{h}/Library/LaunchAgents/com.local.swarm-bridge.plist", "wb"))'
launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/com.local.swarm-bridge.plist
~~~

3. **Verify the background service is running:**

~~~bash
pgrep -fl swarm_bridge.py && curl -s http://127.0.0.1:8001/api/system/info
~~~

   You should see the active Python process ID followed by the JSON telemetry for your
   first configured miner.

4. **Managing the service later:**
   * Stop: `launchctl bootout gui/$(id -u)/com.local.swarm-bridge`
   * Start / reload after editing `swarm_bridge.py` or `best_diffs.json`:
     `launchctl bootout gui/$(id -u)/com.local.swarm-bridge 2>/dev/null; launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/com.local.swarm-bridge.plist`

#### Optional Tip: One-Click macOS Menu Bar Controller (`SwarmBridgeMenu.app`)

If you prefer starting, restarting, or stopping the background bridge from the macOS
menu bar instead of opening Terminal, compile this native status bar helper into
`/Applications/SwarmBridgeMenu.app` with a matching pickaxe app icon (`AppIcon.icns`):

* **Immediate Startup Feedback (`⛏️ Starting...`):** Clicking **Start Bridge** switches
  the menu bar icon to `⛏️ Starting...` immediately, tears down any stale process,
  re-bootstraps the `LaunchAgent`, and verifies that your first configured bridge HTTP
  port in `~/swarm-bridge/swarm_bridge.py` is actively accepting connections before
  switching to **`⛏️ ON`**.
* **Clean Start / Restart in One Action:** Clicking **Start Bridge** while the bridge
  is already running cleanly restarts the background service with a fresh PID.

~~~bash
mkdir -p /Applications/SwarmBridgeMenu.app/Contents/MacOS /Applications/SwarmBridgeMenu.app/Contents/Resources

cat << 'EOF' > /tmp/make_icon.swift
import Cocoa

let size = 1024
guard let rep = NSBitmapImageRep(
    bitmapDataPlanes: nil,
    pixelsWide: size,
    pixelsHigh: size,
    bitsPerSample: 8,
    samplesPerPixel: 4,
    hasAlpha: true,
    isPlanar: false,
    colorSpaceName: .deviceRGB,
    bytesPerRow: 0,
    bitsPerPixel: 0
) else { exit(1) }

NSGraphicsContext.saveGraphicsState()
NSGraphicsContext.current = NSGraphicsContext(bitmapImageRep: rep)

let inset: CGFloat = 100
let rect = NSRect(x: inset, y: inset, width: CGFloat(size) - inset * 2, height: CGFloat(size) - inset * 2)
let path = NSBezierPath(roundedRect: rect, xRadius: 185, yRadius: 185)

NSColor(calibratedRed: 0.06, green: 0.09, blue: 0.14, alpha: 1.0).setFill()
path.fill()

NSColor(calibratedRed: 0.97, green: 0.58, blue: 0.10, alpha: 0.65).setStroke()
path.lineWidth = 14
path.stroke()

let str = "⛏️" as NSString
let attrs: [NSAttributedString.Key: Any] = [.font: NSFont.systemFont(ofSize: 520)]
let textSize = str.size(withAttributes: attrs)
str.draw(
    at: NSPoint(x: (CGFloat(size) - textSize.width) / 2.0, y: (CGFloat(size) - textSize.height) / 2.0 - 10),
    withAttributes: attrs
)

NSGraphicsContext.restoreGraphicsState()

if let png = rep.representation(using: .png, properties: [:]) {
    try png.write(to: URL(fileURLWithPath: "/tmp/SwarmBridgeIcon.png"))
}
EOF

swift /tmp/make_icon.swift
rm -rf /tmp/SwarmBridge.iconset && mkdir -p /tmp/SwarmBridge.iconset
for sz in 16 32 128 256 512; do
    sips -z $sz $sz /tmp/SwarmBridgeIcon.png --out /tmp/SwarmBridge.iconset/icon_${sz}x${sz}.png >/dev/null
    sz2=$((sz * 2))
    sips -z $sz2 $sz2 /tmp/SwarmBridgeIcon.png --out /tmp/SwarmBridge.iconset/icon_${sz}x${sz}@2x.png >/dev/null
done
iconutil -c icns /tmp/SwarmBridge.iconset -o /Applications/SwarmBridgeMenu.app/Contents/Resources/AppIcon.icns
rm -rf /tmp/SwarmBridge.iconset /tmp/SwarmBridgeIcon.png /tmp/make_icon.swift

cat << 'EOF' > /Applications/SwarmBridgeMenu.app/Contents/Info.plist
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>CFBundleExecutable</key>
    <string>SwarmBridgeMenu</string>
    <key>CFBundleIconFile</key>
    <string>AppIcon</string>
    <key>CFBundleIdentifier</key>
    <string>com.local.swarm-bridge-menu</string>
    <key>CFBundleName</key>
    <string>SwarmBridgeMenu</string>
    <key>CFBundlePackageType</key>
    <string>APPL</string>
    <key>LSUIElement</key>
    <true/>
</dict>
</plist>
EOF

cat << 'EOF' > ~/swarm-bridge/SwarmBridgeMenu.swift
import Cocoa

class AppDelegate: NSObject, NSApplicationDelegate {
    var statusItem: NSStatusItem!
    var statusMenuItem: NSMenuItem!
    var startMenuItem: NSMenuItem!
    var stopMenuItem: NSMenuItem!
    var isStarting = false
    let home = NSHomeDirectory()
    let label = "com.local.swarm-bridge"
    let uid = String(getuid())

    var plistPath: String {
        return (home as NSString).appendingPathComponent("Library/LaunchAgents/com.local.swarm-bridge.plist")
    }

    var scriptPath: String {
        return (home as NSString).appendingPathComponent("swarm-bridge/swarm_bridge.py")
    }

    func detectFirstPort() -> Int {
        guard let text = try? String(contentsOfFile: scriptPath, encoding: .utf8),
              let regex = try? NSRegularExpression(pattern: #"["']port["']\s*:\s*(\d+)"#),
              let match = regex.firstMatch(in: text, range: NSRange(text.startIndex..., in: text)),
              let range = Range(match.range(at: 1), in: text),
              let port = Int(text[range]) else {
            return 8001
        }
        return port
    }

    func applicationDidFinishLaunching(_ notification: Notification) {
        statusItem = NSStatusBar.system.statusItem(withLength: NSStatusItem.variableLength)
        let menu = NSMenu()

        statusMenuItem = NSMenuItem(title: "Status: Checking...", action: nil, keyEquivalent: "")
        statusMenuItem.isEnabled = false
        menu.addItem(statusMenuItem)
        menu.addItem(NSMenuItem.separator())

        startMenuItem = NSMenuItem(title: "Start Bridge", action: #selector(startBridge), keyEquivalent: "s")
        startMenuItem.target = self
        menu.addItem(startMenuItem)

        stopMenuItem = NSMenuItem(title: "Stop Bridge", action: #selector(stopBridge), keyEquivalent: "")
        stopMenuItem.target = self
        menu.addItem(stopMenuItem)

        menu.addItem(NSMenuItem.separator())
        let quitItem = NSMenuItem(title: "Quit Menu Icon", action: #selector(NSApplication.terminate(_:)), keyEquivalent: "q")
        menu.addItem(quitItem)

        statusItem.menu = menu
        refreshStatus()
        Timer.scheduledTimer(withTimeInterval: 3.0, repeats: true) { [weak self] _ in
            guard let self = self, !self.isStarting else { return }
            self.refreshStatus()
        }
    }

    @discardableResult
    func runCmd(_ path: String, _ args: [String]) -> (Int32, String) {
        let task = Process()
        task.executableURL = URL(fileURLWithPath: path)
        task.arguments = args
        let pipe = Pipe()
        task.standardOutput = pipe
        task.standardError = pipe
        try? task.run()
        task.waitUntilExit()
        let out = String(data: pipe.fileHandleForReading.readDataToEndOfFile(), encoding: .utf8) ?? ""
        return (task.terminationStatus, out)
    }

    func isProcessRunning() -> Bool {
        let (code, out) = runCmd("/usr/bin/pgrep", ["-f", "swarm_bridge.py"])
        return code == 0 && !out.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty
    }

    func isHttpReady() -> Bool {
        let port = detectFirstPort()
        guard let url = URL(string: "http://127.0.0.1:\(port)/api/system/info") else { return false }
        let sem = DispatchSemaphore(value: 0)
        var ready = false
        var req = URLRequest(url: url)
        req.timeoutInterval = 0.8
        URLSession.shared.dataTask(with: req) { _, resp, _ in
            if let http = resp as? HTTPURLResponse, (200...599).contains(http.statusCode) {
                ready = true
            }
            sem.signal()
        }.resume()
        _ = sem.wait(timeout: .now() + 1.0)
        return ready
    }

    func isBridgeOnline() -> Bool {
        return isProcessRunning() && isHttpReady()
    }

    func teardownService() {
        runCmd("/bin/launchctl", ["bootout", "gui/\(uid)/\(label)"])
        runCmd("/usr/bin/pkill", ["-f", "swarm_bridge.py"])
    }

    @objc func startBridge() {
        guard !isStarting else { return }
        isStarting = true
        statusItem.button?.title = "⛏️ Starting..."
        statusMenuItem.title = "Bridge: Starting..."
        startMenuItem.isEnabled = false
        stopMenuItem.isEnabled = false

        DispatchQueue.global(qos: .userInitiated).async {
            self.teardownService()
            Thread.sleep(forTimeInterval: 0.35)
            self.runCmd("/bin/launchctl", ["enable", "gui/\(self.uid)/\(self.label)"])
            self.runCmd("/bin/launchctl", ["bootstrap", "gui/\(self.uid)", self.plistPath])
            self.runCmd("/bin/launchctl", ["kickstart", "-k", "gui/\(self.uid)/\(self.label)"])

            for _ in 0..<30 {
                if self.isBridgeOnline() {
                    break
                }
                Thread.sleep(forTimeInterval: 0.5)
            }

            DispatchQueue.main.async {
                self.isStarting = false
                self.refreshStatus()
            }
        }
    }

    @objc func stopBridge() {
        guard !isStarting else { return }
        statusItem.button?.title = "⛏️ Stopping..."
        statusMenuItem.title = "Bridge: Stopping..."
        startMenuItem.isEnabled = false
        stopMenuItem.isEnabled = false

        DispatchQueue.global(qos: .userInitiated).async {
            self.teardownService()
            Thread.sleep(forTimeInterval: 0.4)
            DispatchQueue.main.async {
                self.refreshStatus()
            }
        }
    }

    func refreshStatus() {
        guard !isStarting else { return }
        let running = isBridgeOnline()
        statusItem.button?.title = running ? "⛏️ ON" : "⛏️ OFF"
        statusMenuItem.title = running ? "Bridge: Running" : "Bridge: Stopped"
        startMenuItem.isEnabled = true
        stopMenuItem.isEnabled = running
    }
}

let app = NSApplication.shared
app.setActivationPolicy(.accessory)
let delegate = AppDelegate()
app.delegate = delegate
app.run()
EOF

swiftc -framework Cocoa ~/swarm-bridge/SwarmBridgeMenu.swift -o /Applications/SwarmBridgeMenu.app/Contents/MacOS/SwarmBridgeMenu
/System/Library/Frameworks/CoreServices.framework/Frameworks/LaunchServices.framework/Support/lsregister -f /Applications/SwarmBridgeMenu.app
open /Applications/SwarmBridgeMenu.app
~~~

To launch the menu bar icon automatically whenever you log in, open **System Settings →
General → Login Items**, click `+`, and select `SwarmBridgeMenu` from `/Applications`.

### Option B: Linux / Raspberry Pi (`systemd`)

1. Create a `systemd` unit file (replace `YOUR_USERNAME` with your Linux username):

~~~bash
sudo tee /etc/systemd/system/swarm-bridge.service > /dev/null << 'EOF'
[Unit]
Description=AxeOS Swarm Bridge
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=YOUR_USERNAME
ExecStart=/usr/bin/python3 /home/YOUR_USERNAME/swarm-bridge/swarm_bridge.py
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
EOF
sudo sed -i "s/YOUR_USERNAME/$(whoami)/g" /etc/systemd/system/swarm-bridge.service
sudo systemctl daemon-reload
sudo systemctl enable --now swarm-bridge.service
~~~

2. **Verify & manage the service later:**
   * Verify it is active: `sudo systemctl status swarm-bridge.service`
   * Restart after editing `swarm_bridge.py` or `best_diffs.json`:
     `sudo systemctl restart swarm-bridge.service`

---

## Troubleshooting

* **`{"error":"miner offline"}` (HTTP 503):** The bridge is running, but it cannot reach
  the miner's LAN IP or API port (`4028` for AvalonOS, `80` for THOR OS v2). Confirm
  the miner is powered on, on the same subnet, and at the IP configured in `MINERS`.
* **Manual edits to `best_diffs.json` aren't showing up:** Confirm the JSON key
  matches the miner's exact `"name"` in `MINERS` (case-sensitive), validate syntax with
  `python3 -m json.tool ~/swarm-bridge/best_diffs.json`, and restart the bridge so it
  reloads the file.
* **`SyntaxError` with backslashes inside f-strings on macOS:** Stock `/usr/bin/python3`
  is typically Python `3.9.x` (prior to PEP 701 in Python `3.12`), so one-liner shell
  commands shouldn't place `\"` inside `{...}` f-string expressions. `swarm_bridge.py`
  itself is Python `3.7+` safe.
* **`curl` works on `127.0.0.1`, but another computer cannot connect:** Check your
  bridge host's firewall settings (on macOS, **System Settings → Network → Firewall**—allow
  incoming connections for `python3` or disable stealth blocking on your local LAN).
* **Bridged rows dim and show `(Offline · retrying...)`:** The browser could not reach
  your bridge host on the last poll cycle. Verify the host machine did not go to sleep
  and that the background service is running (`⛏️ ON`); once restarted, the dashboard
  automatically reconnects within ~3.5 seconds.
