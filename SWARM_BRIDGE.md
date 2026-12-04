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
>   miners will appear stale or offline.
> * **Command-Line Comfort Required:** Setup involves editing a Python configuration
>   file and running commands in a terminal.
> * **Tested Compatibility:** Only tested with **Canaan Avalon Nano 3S** (`AvalonOS` /
>   CGMiner TCP port `4028`) and **Hammer Miner Thor P2** (`THOR OS v2.0.0` HTTP REST
>   API).

---

## How It Works

1. A background thread polls each miner in your `MINERS` configuration every 5 seconds
   (`POLL_INTERVAL`).
   * `"cgminer"` targets are queried over TCP port `4028` (`summary`, `estats`, `pools`,
     `version`).
   * `"thor_v2"` targets are queried over HTTP (`/v2/miner/status`, `/v2/device/info`,
     `/v2/device/status`).
2. `swarm_bridge.py` normalizes hashrate (`GH/s`), power (`W`), temperatures (`°C`), fan
   speeds (`RPM` and `%`), share counts, best difficulty, and network latency into
   AxeOS's `/api/system/info` and `/api/system/asic` JSON format.
3. Each configured miner is served on its own local port (`8001`, `8002`, etc.) with
   `Access-Control-Allow-Origin: *` headers so any browser on your LAN can fetch
   telemetry directly.

---

## Step 1: Install the Bookmarklet & Download `swarm_bridge.py`

Before setting up the bridge, make sure you have already added the **AxeOS Swarm+**
bookmarklet to your browser (see **[Installation in README.md](./README.md#installation)**).

Next, log into your always-on host machine, open a terminal, and confirm **Python 3** is
installed (no third-party `pip` packages are needed—the script uses only the Python
standard library):

~~~bash
python3 --version
mkdir -p ~/swarm-bridge
curl -fsSL [https://raw.githubusercontent.com/metaprinter/AxeOS-Swarm-Plus/main/swarm_bridge.py](https://raw.githubusercontent.com/metaprinter/AxeOS-Swarm-Plus/main/swarm_bridge.py) -o ~/swarm-bridge/swarm_bridge.py
~~~

---

## Step 2: Configure Your Miners

`swarm_bridge.py` ships with generic placeholder IP addresses. Open
`~/swarm-bridge/swarm_bridge.py` in your preferred terminal editor
(`nano ~/swarm-bridge/swarm_bridge.py`) and edit the `MINERS` list near the top of the
file:

~~~python
MINERS = [
    {"name": "AvalonNano3S-1", "ip": "192.168.1.101", "port": 8001, "type": "cgminer"},
    {"name": "AvalonNano3S-2", "ip": "192.168.1.102", "port": 8002, "type": "cgminer"},
    {"name": "ThorP2",         "ip": "192.168.1.110", "port": 8003, "type": "thor_v2"},
]
~~~

* **`name`:** The hostname displayed in the AxeOS Swarm table, Best/Worst superlative
  pills, and milestone alerts.
* **`ip`:** The miner's local LAN IP address (assign DHCP reservations on your router
  so these IPs do not change).
* **`port`:** A unique unused TCP port on your bridge host (`8001`, `8002`, `8003`,
  etc.).
* **`type`:** Use `"cgminer"` for Canaan Avalon Nano 3S (`AvalonOS`) or `"thor_v2"` for
  Hammer Miner Thor P2 (`THOR OS v2`).

Save and exit (`Ctrl + O`, `Enter`, `Ctrl + X` in `nano`).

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
curl -s [http://127.0.0.1:8001/api/system/info](http://127.0.0.1:8001/api/system/info) | python3 -m json.tool
~~~

If you see JSON containing `"hostname"`, `"hashRate"`, `"power"`, and `"temp"`, the
bridge is working.

---

## Step 4: Add Bridged Miners in AxeOS Swarm+

1. Open your **AxeOS Swarm** page (`http://YOUR-AXEOS-IP/#/swarm`) and click the
   **AxeOS Swarm+** bookmark you installed in Step 1.
2. Click `+ Bridge` in the top-right command bar near **Show Controls**.
3. Paste one or more comma-separated `host-ip:port` addresses printed in Step 3 (for
   example, `192.168.1.50:8001, 192.168.1.50:8002, 192.168.1.50:8003`) and click **OK**.
4. Bridged rows appear in the table, fold into the top summary cards and Best/Worst
   pills, and sort alongside native AxeOS miners. Click the `✕` next to a bridged
   address at any time to remove it.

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
2. Generate the user `LaunchAgent` plist and load the background service:

~~~bash
mkdir -p ~/Library/LaunchAgents
python3 -c 'import os, plistlib; h = os.path.expanduser("~"); plistlib.dump({"Label": "com.local.swarm-bridge", "ProgramArguments": ["/usr/bin/python3", f"{h}/swarm-bridge/swarm_bridge.py"], "RunAtLoad": True, "KeepAlive": True}, open(f"{h}/Library/LaunchAgents/com.local.swarm-bridge.plist", "wb"))'
launchctl load ~/Library/LaunchAgents/com.local.swarm-bridge.plist
~~~

3. **Verify the background service is running:**

~~~bash
launchctl list | grep swarm-bridge && curl -s [http://127.0.0.1:8001/api/system/info](http://127.0.0.1:8001/api/system/info)
~~~

   You should see a numeric process ID next to `com.local.swarm-bridge` followed by the
   JSON telemetry for your first configured miner.

4. **Managing the service later:**
   * Stop/unload: `launchctl unload ~/Library/LaunchAgents/com.local.swarm-bridge.plist`
   * Reload after editing `swarm_bridge.py`:
     `launchctl unload ~/Library/LaunchAgents/com.local.swarm-bridge.plist && launchctl load ~/Library/LaunchAgents/com.local.swarm-bridge.plist`

#### Optional Tip: One-Click macOS Menu Bar Toggle

If you prefer starting, stopping, or restarting the background bridge from the macOS
menu bar instead of opening Terminal, compile this lightweight native status bar
helper (`⛏️ ON` / `⛏️ OFF`) using Apple's Command Line Tools (`swiftc`):

~~~bash
mkdir -p ~/Applications/SwarmBridgeMenu.app/Contents/MacOS
python3 -c 'import os, plistlib; h = os.path.expanduser("~"); plistlib.dump({"CFBundleExecutable": "SwarmBridgeMenu", "CFBundleIdentifier": "com.local.swarm-bridge-menu", "CFBundleName": "SwarmBridgeMenu", "LSUIElement": True}, open(f"{h}/Applications/SwarmBridgeMenu.app/Contents/Info.plist", "wb"))'

cat << 'EOF' > ~/swarm-bridge/SwarmBridgeMenu.swift
import Cocoa

class AppDelegate: NSObject, NSApplicationDelegate {
    var statusItem: NSStatusItem!
    var statusMenuItem: NSMenuItem!
    var toggleMenuItem: NSMenuItem!
    var restartMenuItem: NSMenuItem!
    let plistPath = (NSHomeDirectory() as NSString).appendingPathComponent("Library/LaunchAgents/com.local.swarm-bridge.plist")
    let label = "com.local.swarm-bridge"

    func applicationDidFinishLaunching(_ notification: Notification) {
        statusItem = NSStatusBar.system.statusItem(withLength: NSStatusItem.variableLength)
        let menu = NSMenu()

        statusMenuItem = NSMenuItem(title: "Status: Checking...", action: nil, keyEquivalent: "")
        statusMenuItem.isEnabled = false
        menu.addItem(statusMenuItem)
        menu.addItem(NSMenuItem.separator())

        toggleMenuItem = NSMenuItem(title: "Stop Bridge", action: #selector(toggleBridge), keyEquivalent: "")
        toggleMenuItem.target = self
        menu.addItem(toggleMenuItem)

        restartMenuItem = NSMenuItem(title: "Restart Bridge", action: #selector(restartBridge), keyEquivalent: "r")
        restartMenuItem.target = self
        menu.addItem(restartMenuItem)

        menu.addItem(NSMenuItem.separator())
        let quitItem = NSMenuItem(title: "Quit Menu Icon", action: #selector(NSApplication.terminate(_:)), keyEquivalent: "q")
        menu.addItem(quitItem)

        statusItem.menu = menu
        refreshStatus()
        Timer.scheduledTimer(withTimeInterval: 5.0, repeats: true) { [weak self] _ in
            self?.refreshStatus()
        }
    }

    func isRunning() -> Bool {
        let task = Process()
        task.executableURL = URL(fileURLWithPath: "/bin/launchctl")
        task.arguments = ["list"]
        let pipe = Pipe()
        task.standardOutput = pipe
        try? task.run()
        task.waitUntilExit()
        let data = pipe.fileHandleForReading.readDataToEndOfFile()
        let output = String(data: data, encoding: .utf8) ?? ""
        for line in output.components(separatedBy: "\n") where line.contains(label) {
            let cols = line.split(separator: "\t")
            if let pid = cols.first, pid != "-" {
                return true
            }
        }
        return false
    }

    func runLaunchctl(_ args: [String]) {
        let task = Process()
        task.executableURL = URL(fileURLWithPath: "/bin/launchctl")
        task.arguments = args
        try? task.run()
        task.waitUntilExit()
    }

    @objc func toggleBridge() {
        if isRunning() {
            runLaunchctl(["unload", plistPath])
        } else {
            runLaunchctl(["load", plistPath])
        }
        DispatchQueue.main.asyncAfter(deadline: .now() + 0.4) {
            self.refreshStatus()
        }
    }

    @objc func restartBridge() {
        runLaunchctl(["unload", plistPath])
        runLaunchctl(["load", plistPath])
        DispatchQueue.main.asyncAfter(deadline: .now() + 0.5) {
            self.refreshStatus()
        }
    }

    func refreshStatus() {
        let running = isRunning()
        statusItem.button?.title = running ? "⛏️ ON" : "⛏️ OFF"
        statusMenuItem.title = running ? "Bridge: Running" : "Bridge: Stopped"
        toggleMenuItem.title = running ? "Stop Bridge" : "Start Bridge"
        restartMenuItem.isEnabled = running
    }
}

let app = NSApplication.shared
app.setActivationPolicy(.accessory)
let delegate = AppDelegate()
app.delegate = delegate
app.run()
EOF

swiftc -framework Cocoa ~/swarm-bridge/SwarmBridgeMenu.swift -o ~/Applications/SwarmBridgeMenu.app/Contents/MacOS/SwarmBridgeMenu
open ~/Applications/SwarmBridgeMenu.app
~~~

To launch the menu bar icon automatically whenever you log in, open **System Settings →
General → Login Items**, click `+`, and select `SwarmBridgeMenu` from your user
`Applications` folder.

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
   * Restart after editing `swarm_bridge.py`:
     `sudo systemctl restart swarm-bridge.service`

---

## Troubleshooting

* **`{"error":"miner offline"}` (HTTP 503):** The bridge is running, but it cannot reach
  the miner's LAN IP or API port (`4028` for AvalonOS, `80` for THOR OS v2). Confirm
  the miner is powered on, on the same subnet, and at the IP configured in `MINERS`.
* **`curl` works on `127.0.0.1`, but another computer cannot connect:** Check your
  bridge host's firewall settings (on macOS, **System Settings → Network → Firewall**—allow
  incoming connections for `python3` or disable stealth blocking on your local LAN).
* **Bridged rows dim or show stale tooltips:** The browser could not reach your bridge
  host on the last 45-second poll cycle. Verify the host machine did not go to sleep
  and that the background service is still running.
