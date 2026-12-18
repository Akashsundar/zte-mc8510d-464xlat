# 5. Issues found and how they were resolved

## 5.1 No U-Boot environment or password

A full eMMC dump (`mmcblk0`, `mmcblk0boot0`, `mmcblk0boot1`, plus carved
partitions) was searched for U-Boot environment strings and passwords. None
exist: this unit boots through a MediaTek preloader and LK, not U-Boot. There is
no bootloader password to recover, so the config-backup patch is the practical
jailbreak path.

The dump also confirmed:

- `/usr/sbin` is on a read-only squashfs;
- `/tmp` is `tmpfs rw,nosuid,nodev,noexec` — dropbear cannot run from there;
- `/usr/local/sbin` is on a writable overlay and is the correct install target.

Raw dumps and manifests are intentionally **not** included in this repository.

## 5.2 CLAT up but no IPv4 connectivity

Symptom: `clatd` reported `up`, NAT46 control looked correct, but IPv4 pings and
curl failed.

Cause: LAN source addresses were not being translated to the CLAT local address
`192.0.0.1`. The netifd 464xlat handler exports a SNAT rule as interface data;
when that rule is missing, packets leave with LAN addresses and replies do not
return.

Fix: let fw3 install the canonical rule from netifd data (`fw3 -q reload` after
CLAT is up). Verify with:

```sh
iptables -t nat -S POSTROUTING | grep -- '--to-source 192.0.0.1'
```

There must be exactly one rule.

## 5.3 Duplicate SNAT rules

Early attempts added a manual rule via `/etc/firewall.user` and a
`/etc/hotplug.d/iface/99-464xlat-snat` fallback, on top of the fw3-generated
rule. That produced two rules with the same target.

Fix: removed the fallback hotplug, restored `/etc/firewall.user` to stock, and
deleted the manual rule at runtime. The fw3 rule is sufficient and is
recreated automatically on firewall reloads.

## 5.4 Four-minute delay after boot

Symptom: full internet only after ~4 minutes.

Investigation:

- CLAT startup itself took only seconds once WAN6 was up.
- The log showed `S99clat464` spending ~180 s in a polling loop, then running a
  late `network reload`.
- That reload remapped `ccmni1`/`ccmni2` and delayed the IPv6 PDP attach to
  ~235 s, so CLAT only appeared at ~238 s.

Fix: replaced the polling init script with a non-blocking fallback and moved the
real startup into a `zte_wan6` ifup hotplug. Result: WAN6/CLAT ~50 s, full
internet ~90 s.

## 5.5 WAN6 comes up late (modem attach)

The remaining ~50 s is the modem registering on the IPv6-only APN. It is not
something CLAT can speed up. If it ever exceeds ~5 minutes, check SIM signal,
APN profile, and PLMN/RAT selection rather than the CLAT config.

## 5.6 Traceroute stops at 192.0.0.1

Expected with NAT46: ICMP time-exceeded messages are not generated past the CLAT
interface. End-to-end curl/ping tests are the correct verification.

## 5.7 Downstream router running temporary 464xlat

A downstream OpenWrt device had been doing 464xlat temporarily. Once CLAT was
enabled on the MC8510D, the downstream translation became redundant and can be
removed. Keep only one CLAT on the path to avoid double translation.

## 5.8 `uci changes` looks dirty

Normal. See [03-persistence-and-boot.md](03-persistence-and-boot.md#35-uci-changes-that-are-expected-to-remain-staged).
Do not commit `network`.

## 5.9 Web UI vs SSH password

They are independent. The boot prologue re-applies `ROOT_HASH` to `/etc/shadow`,
so changing SSH requires updating both places. The web UI password was never
changed.
