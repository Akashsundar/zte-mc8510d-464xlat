# Security and privacy notes

This repository is safe to publish. It was reviewed for sensitive material and
contains **no**:

- Device-specific passwords (SSH, web UI) or patcher-chosen defaults. The only
  suffix shown is the public model-wide MC8510D constant; no per-device IMEI is
  included.
- Password hashes (`/etc/shadow` / `ROOT_HASH` values)
- IMEI or other device identifiers
- Subscriber public IPv4 or IPv6 addresses
- MAC addresses or link-local addresses tied to the device
- Local/LAN client addresses from the test machine
- Configuration backups, patched backups, or flash images
- Raw command logs that embed live addresses

## Placeholders used

| Placeholder | Meaning |
|---|---|
| `<ROUTER_IP>` | LAN address of the MC8510D |
| `<SSH_PASSWORD>` | User-chosen root SSH password |
| `<WEB_UI_PASSWORD>` | Web UI password (left unchanged) |
| `<BACKUP_PASSWORD_SUFFIX>` | Backup suffix (model-wide constant for MC8510D, documented in [01-jailbreak.md](docs/01-jailbreak.md)); only the IMEI prefix varies |
| `<IMEI>` | Device IMEI (15 digits) |
| `<WORKDIR>` | Local working directory on the PC |
| `<CHOSEN_PASSWORD_HASH>` | SHA-512 crypt hash generated for the new password |

## Before you publish your own version

1. Replace all placeholders with values for **your own** device, locally.
2. Never commit `*.bin`, `*.img`, `backup*`, `flashdump/`, `newhash.txt`,
   or unfiltered command output that shows real addresses.
3. `.gitignore` in this repository blocks those patterns by default.
4. If you paste terminal output into an issue, redact the IMEI, hashes, and
   public IP addresses first.

## Backup password format

For the MC8510D the backup encryption password is `<IMEI>` concatenated directly
with `zteMTK*11Mbb2@1`. This suffix is common to **all MC8510D devices**; only
the leading IMEI differs. The IMEI identifies an individual device and is never
recorded here. Because the suffix is a model-wide constant rather than a
per-device secret, it is documented openly in
[docs/01-jailbreak.md](docs/01-jailbreak.md).

## Operational security

- The web UI password and the SSH password are independent. Keep them different.
- The boot prologue re-applies `ROOT_HASH` to `/etc/shadow` on every boot, so
  changing only `/etc/shadow` will not survive a reboot.
- SSH is exposed on the LAN only (dropbear on port 22, WAN input is REJECT).
- TR-069/CWMP remote management was left untouched.
- Carrier browsing-log collection was disabled by the patcher's default privacy
  block; re-enable it only if required by your carrier.
