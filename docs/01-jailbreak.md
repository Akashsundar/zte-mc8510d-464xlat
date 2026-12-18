# 1. Jailbreak: from config backup to persistent root SSH

The MC8510D firmware is OpenWrt-based but exposes no SSH server by default and
has a read-only `/usr/sbin` (squashfs). The jailbreak is fully offline: patch a
web-UI configuration backup, then restore it. The patch injects a boot prologue
that installs a statically linked dropbear into `/usr/local/sbin` on every boot.

## 1.1 Obtain a configuration backup

1. Log in to the web UI at `<ROUTER_IP>` with `<WEB_UI_PASSWORD>`.
2. Export/download the system configuration backup (`backup.bin`).
3. Note the device IMEI (`<IMEI>`) — it is part of the backup encryption key.

The backup is an OpenSSL-style container: `Salted__` header + salt + 3DES-EDE3-CBC
ciphertext. The password is the device IMEI followed directly by a suffix, with
no separator:

```
<IMEI>zteMTK*11Mbb2@1
```

**`zteMTK*11Mbb2@1` is common to every MC8510D.** Only the leading IMEI is
different from unit to unit. The upstream MC8501 patcher defaults to
`zte*11Mbb2@1` — that is a different model's value; for the MC8510D use the MTK
variant above. Key derivation is OpenSSL `EVP_BytesToKey` with SHA-256, one
iteration, 24-byte key + 8-byte IV.

> The IMEI identifies the individual device, so it is replaced with `<IMEI>`
> everywhere in this repository. The suffix is a model-wide constant, not a
> per-device secret. A wrong IMEI or suffix makes decryption fail with
> "bad padding (wrong IMEI/suffix or corrupt backup)".

## 1.2 Patch and restore

We used the community patcher from
<https://github.com/nanatsu1337/ZTE-MC8501-JAILBREAK> (also available as a
fork at <https://github.com/2017bronxx/ZTE-MC8501-JAILBREAK>).

```sh
python tools/patch_backup.py \
  --backup backup.bin \
  --imei <IMEI> \
  --suffix 'zteMTK*11Mbb2@1' \
  --password <CHOSEN_SSH_PASSWORD> \
  --no-motd \
  --out patched_backup.bin
```

What the patcher does:

- decrypts and untars the outer container;
- extracts `tmp/back_parameter_r1.tgz` and the inner whitelisted files;
- prepends a boot prologue to `/etc/config/ddns` containing `ROOT_HASH`,
  firewall repair, DNS cleanup, and the carrier telemetry opt-out;
- appends a gzip-compressed payload after the `ZZPAYLOADZZ` marker in
  `/etc/manual_apn_v2.db`, containing:
  - `usr/sbin/dropbear` (static aarch64 binary),
  - `etc/init.d/dropbear`,
  - `etc/dropbear/` skeleton;
- re-encrypts and repacks the backup, then self-checks every injected file.

`--no-motd` was used to avoid a custom login banner. The patcher's default
privacy block was kept, which disables the carrier browsing-log collector and
uploader. TR-069/CWMP was left enabled.

Restore `patched_backup.bin` through the web UI. The device reboots and the
prologue runs on the next boot.

## 1.3 Verify SSH

The prologue was observed to:

- copy dropbear to `/usr/local/sbin/dropbear` (mode 755);
- create `/etc/init.d/dropbear` and `/etc/rc.d/S99dropbear`;
- re-apply the root password hash to `/etc/shadow`;
- start dropbear directly, then via the init script if not running.

```sh
ssh root@<ROUTER_IP>        # password: <CHOSEN_SSH_PASSWORD>
id                          # uid=0(root)
pidof dropbear
netstat -lntp | grep ':22'
cat /etc/config/fw3ssh.log   # prologue debug log
```

SSH typically becomes available within ~20–85 seconds of a cold boot.

## 1.4 Where the binaries live and why

| Path | Writable? | Note |
|---|---|---|
| `/usr/sbin` | No | squashfs, read-only |
| `/tmp` | Yes, but `noexec` | cannot execute dropbear from here |
| `/usr/local/sbin` | Yes (overlay) | chosen install location |
| `/opt` | Yes | alternate fallback location |

## 1.5 Changing the SSH password

The patcher sets an initial password. To change it **persistently**, both the
live shadow file and the prologue's `ROOT_HASH` must be updated:

```sh
# On the device, as root; HASH is a SHA-512 crypt string ($6$...)
H='<CHOSEN_PASSWORD_HASH>'
awk -F: -v h="$H" 'BEGIN{OFS=":"} $1=="root"{$2=h} {print}' \
  /etc/shadow > /tmp/.pwshadow
cat /tmp/.pwshadow > /etc/shadow
chmod 600 /etc/shadow
rm -f /tmp/.pwshadow

awk -v h="$H" 'BEGIN{done=0} /^ROOT_HASH=/ {if (!done) {print "ROOT_HASH=\047" h "\047"; done=1} next} {print}' \
  /etc/config/ddns > /tmp/.pwddns
cat /tmp/.pwddns > /etc/config/ddns
chmod 644 /etc/config/ddns
rm -f /tmp/.pwddns
```

Then verify the new password is accepted, the old one is rejected, and that a
reboot preserves the change. The web UI password is stored separately and was
not modified.

## 1.6 Offline backup analysis

Helper scripts (kept out of this repository because they contain device
identifiers) were used to:

- decrypt the patched backup and confirm the prologue, payload marker, and
  injected dropbear binary;
- extract `ROOT_HASH` from the decrypted `etc/config/ddns`;
- search the flash dump for a U-Boot environment/password (none found).

See [05-troubleshooting.md](05-troubleshooting.md).
