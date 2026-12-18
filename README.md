# ZTE MC8510D — persistent root SSH + 464xlat for an IPv6-only SIM

Documentation of an offline configuration-backup jailbreak of the ZTE MC8510D
(MediaTek platform, OpenWrt-based firmware) and the NAT64/464xlat setup that
makes an IPv4-only LAN work behind an IPv6-only mobile APN.

> **Privacy:** every password, IMEI, subscriber address, MAC address, and
> device-specific value has been replaced with a placeholder; the documented
> backup suffix is a model-wide constant shared by all MC8510D units. See
> [SECURITY.md](SECURITY.md). No backup images, flash dumps, password hashes,
> or logs containing live addresses are included.

---

## Topology

```
[ IPv4-only LAN / Wi-Fi clients ]
              |
              | 192.168.0.0/24, gateway <ROUTER_IP>
              v
+---------------------------+
| ZTE MC8510D (upstream)     |
| - root SSH (dropbear)      |
| - 464xlat CLAT (464-clatd) |
| - DNS forwarder (public resolvers) |
| WAN: IPv6-only APN (ccmni2)|
+---------------------------+
              |
              v
       IPv6-only mobile network
       (IPv4 via NAT64 / 64:ff9b::/96)
```

The MC8510D is the upstream gateway. A downstream OpenWrt device that had been
used for temporary 464xlat is no longer required; CLAT now runs on the MC8510D
itself.

---

## Result

| Item | State |
|---|---|
| Persistent root SSH | Works across reboots (`dropbear` in `/usr/local/sbin`) |
| Web UI | Unchanged; still uses its original credentials |
| IPv6 WAN | `zte_wan6` on `ccmni2`, static IPv6 from the APN |
| 464xlat CLAT | `clatd` up on `464-clatd`, proto `464xlat`, local IPv4 `192.0.0.1` |
| NAT64 prefix | RFC 6052 well-known prefix `64:ff9b::/96` |
| DNS | dnsmasq forwards to public IPv4/IPv6 resolvers; CLAT carries IPv4 traffic |
| IPv4 default route | via `464-clatd` |
| IPv6 default route | via `ccmni2` |
| LAN → WAN forwarding | fw3 zone `wan` includes `zte_wan6`; one canonical SNAT rule |
| Cold-boot readiness | WAN6/CLAT ~50 s, full IPv4+IPv6 internet ~90 s, SSH ~85 s |

---

## What was done

1. **Offline backup patch** — downloaded the router's configuration backup from
   the web UI, decrypted it offline (OpenSSL 3DES-EDE3-CBC, key derived from
   IMEI + firmware suffix), injected a boot prologue and a static dropbear
   payload, repacked it, and restored it through the web UI.
   Details: [docs/01-jailbreak.md](docs/01-jailbreak.md)

2. **Password hardening** — replaced the patcher's default SSH password with a
   user-chosen one by updating both `/etc/shadow` and the `ROOT_HASH` used by
   the boot prologue (the prologue re-applies the hash on every boot).
   Details: [docs/01-jailbreak.md](docs/01-jailbreak.md#3-changing-the-ssh-password)

3. **Flash analysis** — dumped the eMMC partitions with SHA-256 verification and
   searched for a U-Boot environment/password. None exists: the device uses a
   MediaTek preloader and LK, so there is no bootloader password to recover.
   Details: [docs/05-troubleshooting.md](docs/05-troubleshooting.md)

4. **464xlat / NAT64** — installed the `464xlat` and `kmod-nat46` packages (plus
   IPv6 firewall tools), enabled the vendor `zte_clatd.sh` helper, pointed LAN
   DNS at public IPv4/IPv6 resolvers, and verified A/AAAA resolution and IPv4
   reachability through CLAT.
   Details: [docs/02-464xlat.md](docs/02-464xlat.md)

5. **Persistence and boot tuning** — installed an interface hotplug that starts
   CLAT as soon as `zte_wan6` comes up, plus a non-blocking `S99` fallback. A
   previously used 180-second polling loop and late `network reload` were
   removed; they were the cause of a ~4-minute delay.
   Details: [docs/03-persistence-and-boot.md](docs/03-persistence-and-boot.md)

6. **Verification** — end-to-end PC tests over Wi-Fi: gateway ping, DNS and
   DNS resolution, IPv4/IPv6 public addresses, ICMP reachability, and
   throughput; repeated after cold boots.
   Details: [docs/04-verification.md](docs/04-verification.md)

---

## Final files on the device

| Path | Purpose |
|---|---|
| `/usr/local/sbin/dropbear` | SSH server (`/usr/sbin` is read-only; `/tmp` is `noexec`) |
| `/etc/init.d/dropbear`, `/etc/rc.d/S99dropbear` | dropbear autostart |
| `/etc/config/ddns` | contains `ROOT_HASH`; boot prologue resets root password from it |
| `/etc/config/zwrt_tunnel` | persisted CLAT section (`type`, `enable`, prefix, address) |
| `/etc/config/zwrt_router` | persisted `dnsmasq.resolvfile` |
| `/etc/resolv-464.conf` | public IPv4/IPv6 resolvers |
| `/etc/hotplug.d/iface/98-464xlat-start` | starts CLAT on `zte_wan6` ifup |
| `/etc/init.d/clat464`, `/etc/rc.d/S99clat464` | non-blocking fallback starter |
| `/etc/firewall.user` | stock file (no custom rules; fw3 owns the SNAT rule) |

Copy-ready versions are in [config/](config/).

---

## Important notes

- **Do not run `uci commit network`.** The `network.zte_wan6` section holds
  dynamic values (APN-assigned IPv6 address, prefix, gateway, DNS) that are
  rewritten at runtime. Committing them can freeze stale addresses.
- `network.clatd` is recreated by the vendor script on every boot and is
  intentionally left uncommitted.
- A normal `uci changes` listing contains staged entries from the router's own
  daemons (dynamic WAN6 values, `tmp_router.firewall_changetime`, dnsmasq and
  firewall regeneration). This is expected, not a leak or a pending edit.
- Traceroute stopping at `192.0.0.1` is normal for NAT46; it is not a failure.
- The config-backup password is the device IMEI followed by `zteMTK*11Mbb2@1`.
  That suffix is the same on every MC8510D; only the IMEI changes. The IMEI is
  redacted throughout this repository.
- Web UI and SSH passwords are deliberately different.

---

## References

- <https://github.com/nanatsu1337/ZTE-MC8501-JAILBREAK>
- <https://github.com/2017bronxx/ZTE-MC8501-JAILBREAK>
- RFC 6052 (IPv4-Embedded IPv6 Address Format)
- RFC 6333 (Dual-Stack Lite / 464xlat building blocks)
