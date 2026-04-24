# 🛡️ Python Automation Tool

<div align="center">

![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Asyncio](https://img.shields.io/badge/Async-asyncio-00BFFF?style=for-the-badge&logo=python&logoColor=white)
![Nmap](https://img.shields.io/badge/Scanner-Nmap-4B0082?style=for-the-badge&logo=linux&logoColor=white)
![Status](https://img.shields.io/badge/Status-Educational-orange?style=for-the-badge)

**An async-powered network reconnaissance tool that automatically identifies open ports and dispatches targeted security checks — built for educational and authorized testing environments.**

[Features](#-features) • [Requirements](#-requirements) • [Installation](#-installation) • [Usage](#-usage) • [Architecture](#-architecture) • [Contributing](#-contributing)

</div>

---

> ⚠️ **Disclaimer:** This tool is intended strictly for **educational purposes** and **authorized penetration testing** on systems you own or have explicit written permission to test. Unauthorized use against systems you do not own is illegal. The authors assume no liability for misuse.

---

## ✨ Features

- ⚡ **Concurrent scanning** — all port handlers run simultaneously via `asyncio.gather`, not sequentially
- 🔍 **Smart port dispatch** — auto-routes open ports to the correct tool (Nikto, nmap scripts)
- 🧠 **Extensible handler registry** — add new service handlers in one line
- 🛡️ **Input validation** — rejects malformed IPs and hostnames before any scan begins
- ⏱️ **Subprocess timeouts** — every tool invocation is bounded; no indefinite hangs
- 📄 **Structured reports** — timestamped scan results saved to `scan_report.txt`
- 🎨 **Color-coded terminal output** — via `colorama`

---

## 🗺️ How It Works

```
Target IP/Hostname
       │
       ▼
  [Nmap Scan]  ──── port range 1–1024, -sV --open
       │
       ▼
 Open Ports List
       │
       ▼
[Handler Registry]
  ├── 80/443/8080/8443  →  Nikto web scan
  ├── 22               →  SSH algorithm audit
  ├── 21               →  FTP anonymous login check
  ├── 3306             →  MySQL empty-password check
  └── other            →  flagged for manual review
       │
       ▼ (all handlers run concurrently)
  [Scan Report]
```

---

## 📦 Requirements

| Dependency | Version | Purpose |
|---|---|---|
| Python | 3.11+ | `X \| Y` type union syntax |
| `python-nmap` | latest | Nmap Python bindings |
| `colorama` | latest | Cross-platform terminal colors |
| `nmap` | system | Port scanning engine |
| `nikto` | system | Web server vulnerability scanner |

---

## ⚙️ Installation

### 1. Clone the repository

```bash
git clone https://github.com/yourusername/python-automation-tool.git
cd python-automation-tool
```

### 2. Install system tools

```bash
# Debian / Ubuntu / Kali
sudo apt install nmap nikto -y
```

### 3. Install Python dependencies

```bash
pip install python-nmap colorama
```

> 💡 Or use a virtual environment:
> ```bash
> python3 -m venv .venv
> source .venv/bin/activate
> pip install python-nmap colorama
> ```

---

## 🚀 Usage

```bash
python3 ai_scanner.py <target>
```

### Examples

```bash
# Scan by IP
python3 ai_scanner.py 192.168.1.10

# Scan by hostname
python3 ai_scanner.py example.local
```

### Sample Output

```
╔═══════════════════════════════════════════╗
║        AI Kali Automation Tool v2.0       ║
║         For Educational Use Only          ║
╚═══════════════════════════════════════════╝

[*] Target: 192.168.1.10
[*] Starting Nmap scan on 192.168.1.10...
[12:01:03] Port 22/tcp open — ssh
[12:01:03] Port 80/tcp open — http
[12:01:03] Port 3306/tcp open — mysql
[*] Analyzing open ports...
[+] Open port: 22
[+] Open port: 80
[+] Open port: 3306
[12:01:08] SSH check on port 22: ...
[12:01:08] Nikto scan completed on 192.168.1.10:80
[12:01:08] MySQL check on port 3306: ...

[+] Report saved: scan_report.txt
```

---

## 🏗️ Architecture

```
ai_scanner.py
│
├── ScanResult          # Typed log entry (dataclass)
├── ScanState           # Owns results list + report generation (dataclass)
│
├── run_command()       # Async subprocess runner with timeout
│
├── Port Handlers       # One coroutine per service
│   ├── handle_http()
│   ├── handle_ssh()
│   ├── handle_ftp()
│   └── handle_mysql()
│
├── _PORT_REGISTRY      # [(frozenset[ports], handler), ...]
├── resolve_handler()   # Looks up handler by port number
│
├── run_nmap_scan()     # Synchronous nmap wrapper → list[int]
├── dispatch_handlers() # asyncio.gather over all matched handlers
│
└── main() / run()      # CLI entry point + asyncio.run()
```

### Adding a New Service Handler

```python
# 1. Define the handler
async def handle_redis(state: ScanState, port: int) -> None:
    output = await run_command(
        ["nmap", "-p", str(port), "--script", "redis-info", state.target]
    )
    state.log(f"Redis check on port {port}: {output}")

# 2. Register it — that's it
_PORT_REGISTRY.append((frozenset({6379}), handle_redis))
```

---

## 📁 Output

After each run, a `scan_report.txt` is written to the working directory:

```
AI Automation Report
Target: 192.168.1.10
Date: 2025-01-15 12:01:03.442187
==================================================
[12:01:03] Port 22/tcp open — ssh
[12:01:03] Port 80/tcp open — http
[12:01:08] Nikto scan completed on 192.168.1.10:80
[12:01:08] SSH check on port 22: ...
```

---

## 🔧 Configuration

Edit the constants at the top of `ai_scanner.py`:

| Constant | Default | Description |
|---|---|---|
| `REPORT_FILE` | `scan_report.txt` | Output report path |
| `PORT_RANGE` | `1-1024` | Nmap port range |
| `SUBPROCESS_TIMEOUT` | `30` | Max seconds per tool |
| `STDOUT_PREVIEW_LEN` | `300` | Chars captured from tool output |

---

<div align="center">
Made for learning. Use responsibly. ⚡
</div>
