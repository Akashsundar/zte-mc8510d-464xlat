#!/usr/bin/env python3
"""Run an arbitrary command on the router over SSH.

No credentials are stored in this file. Set them in the environment first:

    export ROUTER_HOST=<ROUTER_IP>
    export ROUTER_USER=root
    export ROUTER_PASSWORD=<SSH_PASSWORD>

    python scripts/ssh_run.py 'ifstatus clatd | head -20'
"""

from __future__ import annotations

import os
import sys

import paramiko


def main() -> int:
    host = os.environ.get("ROUTER_HOST")
    user = os.environ.get("ROUTER_USER", "root")
    password = os.environ.get("ROUTER_PASSWORD")

    if not host or not password:
        print("set ROUTER_HOST and ROUTER_PASSWORD in the environment", file=sys.stderr)
        return 2

    command = " ".join(sys.argv[1:]) or "true"

    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    try:
        client.connect(
            host,
            port=22,
            username=user,
            password=password,
            timeout=10,
            banner_timeout=15,
            auth_timeout=15,
            look_for_keys=False,
            allow_agent=False,
        )
    except Exception as exc:  # noqa: BLE001 - CLI helper, show the error
        print(f"SSH connect failed: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1

    _, stdout, stderr = client.exec_command(command, timeout=60)
    out = stdout.read().decode("utf-8", "replace")
    err = stderr.read().decode("utf-8", "replace")
    client.close()

    if out:
        sys.stdout.write(out)
    if err:
        sys.stderr.write(err)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
