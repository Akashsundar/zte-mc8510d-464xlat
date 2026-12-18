#!/usr/bin/env python3
"""Read-only audit of the jailbreak + 464xlat setup, with output redaction.

All sensitive values (passwords, hashes, IMEI, MACs, subscriber IP addresses)
are stripped before anything is printed, so the output is safe to paste into an
issue or a README.

    export ROUTER_HOST=<ROUTER_IP>
    export ROUTER_PASSWORD=<SSH_PASSWORD>
    python scripts/audit_464.py > audit-safe.txt
"""

from __future__ import annotations

import os
import re
import sys

import paramiko

CHECKS = [
    ("identity", "id"),
    ("clatd status", "ifstatus clatd 2>&1 | head -20"),
    ("wan6 status", "ifstatus zte_wan6 2>&1 | head -16"),
    ("ipv4 routes", "ip -4 route show"),
    ("nat46", "cat /proc/net/nat46/control 2>/dev/null"),
    ("snat", "iptables -t nat -S POSTROUTING 2>/dev/null | grep 464-clatd || echo NO_RULE"),
    ("dns64", "nslookup -type=AAAA ipv4only.arpa <ROUTER_IP> 2>&1 | tail -8"),
    ("ipv4 test", "curl -4 -sS -m 10 http://ipv4.icanhazip.com || true"),
    ("ipv6 test", "curl -6 -sS -m 10 http://ipv6.icanhazip.com || true"),
    ("persistence", "ls -l /etc/hotplug.d/iface/98-464xlat-start /etc/rc.d/S99clat464 2>&1"),
    ("errors", "logread 2>/dev/null | grep -iE 'clat464|464xlat|clatd|nat46' | grep -iE 'error|fail|cannot|refused' | tail -10 || echo NONE"),
]

# Keep only documentation / test values; redact everything else.
IPV4_ALLOW = {
    "192.0.0.1",     # CLAT local address
    "192.0.2.1",     # documentation
    "192.0.2.2",
    "1.1.1.1",       # public test destination
    "8.8.8.8",
}
IPV6_ALLOW_PREFIXES = ("64:ff9b::",)  # RFC 6052 test synthesis

IPV4_RE = re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")
IPV6_RE = re.compile(r"\b(?:[0-9a-fA-F]{1,4}:){2,7}[0-9a-fA-F]{0,4}\b")
MAC_RE = re.compile(r"\b(?:[0-9a-fA-F]{2}:){5}[0-9a-fA-F]{2}\b")
IMEI_RE = re.compile(r"\b\d{15}\b")
HASH_RE = re.compile(r"\$6\$[^\s:']+")


def redact(text: str) -> str:
    text = HASH_RE.sub("<HASH_REDACTED>", text)
    text = IMEI_RE.sub("<ID_REDACTED>", text)
    text = MAC_RE.sub("<MAC_REDACTED>", text)

    def ipv4(match: re.Match[str]) -> str:
        value = match.group(0)
        return value if value in IPV4_ALLOW else "<IPV4_REDACTED>"

    def ipv6(match: re.Match[str]) -> str:
        value = match.group(0)
        if value.lower().startswith(IPV6_ALLOW_PREFIXES):
            return value
        return "<IPV6_REDACTED>"

    text = IPV6_RE.sub(ipv6, text)
    text = IPV4_RE.sub(ipv4, text)
    return text


def main() -> int:
    host = os.environ.get("ROUTER_HOST")
    password = os.environ.get("ROUTER_PASSWORD")
    if not host or not password:
        print("set ROUTER_HOST and ROUTER_PASSWORD in the environment", file=sys.stderr)
        return 2

    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    try:
        client.connect(
            host,
            port=22,
            username=os.environ.get("ROUTER_USER", "root"),
            password=password,
            timeout=10,
            banner_timeout=15,
            auth_timeout=15,
            look_for_keys=False,
            allow_agent=False,
        )
    except Exception as exc:  # noqa: BLE001
        print(f"SSH connect failed: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1

    for label, command in CHECKS:
        command = command.replace("<ROUTER_IP>", host)
        _, stdout, stderr = client.exec_command(command, timeout=30)
        out = stdout.read().decode("utf-8", "replace").strip()
        err = stderr.read().decode("utf-8", "replace").strip()
        print(f"=== {label} ===")
        if out:
            print(redact(out))
        if err:
            print("[stderr] " + redact(err))
        print()

    client.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
