#!/usr/bin/env python3

import asyncio
import datetime
import ipaddress
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Awaitable, Callable

import nmap
from colorama import Fore, Style, init

init(autoreset=True)

# ── Constants ─────────────────────────────────────────────────────────────────

REPORT_FILE = Path("scan_report.txt")
PORT_RANGE = "1-1024"
SUBPROCESS_TIMEOUT = 30          # seconds per tool invocation
STDOUT_PREVIEW_LEN = 300         # chars captured from tool output

# ── Data model ────────────────────────────────────────────────────────────────

@dataclass
class ScanResult:
    timestamp: str
    message: str

    def __str__(self) -> str:
        return f"[{self.timestamp}] {self.message}"


@dataclass
class ScanState:
    target: str
    results: list[ScanResult] = field(default_factory=list)

    def log(self, message: str) -> None:
        timestamp = datetime.datetime.now().strftime("%H:%M:%S")
        entry = ScanResult(timestamp=timestamp, message=message)
        self.results.append(entry)
        print(Fore.WHITE + str(entry))

    def generate_report(self) -> None:
        lines = [
            "AI Automation Report",
            f"Target: {self.target}",
            f"Date: {datetime.datetime.now()}",
            "=" * 50,
            *(str(r) for r in self.results),
        ]
        REPORT_FILE.write_text("\n".join(lines) + "\n")
        print(Fore.GREEN + f"\n[+] Report saved: {REPORT_FILE}")


# ── Subprocess helper ─────────────────────────────────────────────────────────

async def run_command(cmd: list[str], timeout: int = SUBPROCESS_TIMEOUT) -> str:
    """Run a subprocess asynchronously; return truncated stdout."""
    try:
        proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, _ = await asyncio.wait_for(proc.communicate(), timeout=timeout)
        return stdout.decode(errors="replace")[:STDOUT_PREVIEW_LEN]
    except asyncio.TimeoutError:
        print(Fore.RED + f"[!] Timed out: {' '.join(cmd)}")
        return ""
    except FileNotFoundError:
        print(Fore.RED + f"[!] Tool not found: {cmd[0]}")
        return ""


# ── Port handlers ─────────────────────────────────────────────────────────────

async def handle_http(state: ScanState, port: int) -> None:
    print(Fore.YELLOW + f"[*] Running Nikto on {state.target}:{port}")
    await run_command(["nikto", "-h", state.target, "-p", str(port)])
    state.log(f"Nikto scan completed on {state.target}:{port}")


async def handle_ssh(state: ScanState, port: int) -> None:
    output = await run_command(
        ["nmap", "-p", str(port), "--script", "ssh2-enum-algos", state.target]
    )
    state.log(f"SSH check on port {port}: {output}")


async def handle_ftp(state: ScanState, port: int) -> None:
    output = await run_command(
        ["nmap", "-p", str(port), "--script", "ftp-anon", state.target]
    )
    state.log(f"FTP check on port {port}: {output}")


async def handle_mysql(state: ScanState, port: int) -> None:
    output = await run_command(
        ["nmap", "-p", str(port), "--script", "mysql-empty-password", state.target]
    )
    state.log(f"MySQL check on port {port}: {output}")


# ── Port handler registry ─────────────────────────────────────────────────────

PortHandler = Callable[[ScanState, int], Awaitable[None]]

_PORT_REGISTRY: list[tuple[frozenset[int], PortHandler]] = [
    (frozenset({80, 443, 8080, 8443}), handle_http),
    (frozenset({22}),                  handle_ssh),
    (frozenset({21}),                  handle_ftp),
    (frozenset({3306}),                handle_mysql),
]


def resolve_handler(port: int) -> PortHandler | None:
    return next(
        (handler for ports, handler in _PORT_REGISTRY if port in ports),
        None,
    )


# ── Nmap scan ─────────────────────────────────────────────────────────────────

def run_nmap_scan(state: ScanState) -> list[int]:
    print(Fore.YELLOW + f"\n[*] Starting Nmap scan on {state.target}...")
    nm = nmap.PortScanner()

    try:
        nm.scan(state.target, PORT_RANGE, "-sV --open")
    except Exception as exc:
        print(Fore.RED + f"[!] Nmap scan failed: {exc}")
        return []

    open_ports: list[int] = []

    for host in nm.all_hosts():
        for proto in nm[host].all_protocols():
            for port, data in nm[host][proto].items():
                if data["state"] == "open":
                    open_ports.append(port)
                    state.log(f"Port {port}/{proto} open — {data['name']}")

    return open_ports


# ── Decision engine ───────────────────────────────────────────────────────────

async def dispatch_handlers(state: ScanState, open_ports: list[int]) -> None:
    print(Fore.YELLOW + "[*] Analyzing open ports...")

    tasks: list[Awaitable[None]] = []

    for port in open_ports:
        print(Fore.GREEN + f"[+] Open port: {port}")
        handler = resolve_handler(port)
        if handler:
            tasks.append(handler(state, port))
        else:
            state.log(f"Port {port} on {state.target} — manual review needed")

    if tasks:
        await asyncio.gather(*tasks)


# ── Input validation ──────────────────────────────────────────────────────────

def is_valid_target(target: str) -> bool:
    try:
        ipaddress.ip_address(target)
        return True
    except ValueError:
        # Accept basic hostnames / FQDNs
        return bool(target) and all(c.isalnum() or c in "-._" for c in target)


# ── UI ────────────────────────────────────────────────────────────────────────

def banner() -> None:
    print(Fore.CYAN + """
╔═══════════════════════════════════════════╗
║        AI Kali Automation Tool v2.0       ║
║         For Educational Use Only          ║
╚═══════════════════════════════════════════╝
""" + Style.RESET_ALL)


# ── Entry point ───────────────────────────────────────────────────────────────

async def run(target: str) -> None:
    state = ScanState(target=target)
    banner()
    print(Fore.YELLOW + f"[*] Target: {target}")

    open_ports = run_nmap_scan(state)

    if open_ports:
        await dispatch_handlers(state, open_ports)
    else:
        print(Fore.RED + "[!] No open ports found.")

    state.generate_report()


def main() -> None:
    if len(sys.argv) != 2:
        print(Fore.RED + "[!] Usage: python3 ai_scanner.py <target_ip>")
        sys.exit(1)

    target = sys.argv[1]

    if not is_valid_target(target):
        print(Fore.RED + f"[!] Invalid target: '{target}'")
        sys.exit(1)

    asyncio.run(run(target))


if __name__ == "__main__":
    main()