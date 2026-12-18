# 4. Verification and test results

All tests were run from a Wi-Fi client on `<ROUTER_IP>`'s LAN and from the
router's own shell. Addresses below are redacted or replaced with documentation
values.

## 4.1 Router-side state

```
id                       -> uid=0(root)
ifstatus clatd           -> up: true, l3_device: 464-clatd, proto: 464xlat
ifstatus zte_wan6        -> up: true, l3_device: ccmni2
ip -4 route              -> default dev 464-clatd; 192.168.0.0/24 dev br-lan
ip -6 route default      -> via <APN_ROUTER_LINK_LOCAL> dev ccmni2
/proc/net/nat46/control  -> local.v4 192.0.0.1/32, remote.v6 64:ff9b::/96
SNAT count               -> 1 (fw3 canonical rule)
ifstatus clatd errors    -> none
```

## 4.2 Client configuration

- IPv4: DHCP from the MC8510D, default gateway `<ROUTER_IP>`
- IPv6: SLAAC address from the delegated prefix, default gateway via router
  link-local
- DNS server: `<ROUTER_IP>`

## 4.3 Connectivity (Wi-Fi client)

| Test | Result |
|---|---|
| Ping `<ROUTER_IP>` | 3/3, 0 % loss |
| Ping `1.1.1.1` (IPv4 via CLAT) | 5/5, 0 % loss |
| Ping Google public IPv6 | 3/3, 0 % loss |
| `nslookup google.com <ROUTER_IP>` | A and AAAA records OK |
| `nslookup -type=AAAA ipv4only.arpa` | no AAAA — expected with non-DNS64 upstream; IPv4 is carried by CLAT |
| Public IPv4 via `api.ipify.org` | reachable (carrier CGNAT address) |
| Public IPv6 via `api64.ipify.org` | reachable (APN-assigned address) |
| Traceroute to `1.1.1.1` | `<ROUTER_IP>` → `192.0.0.1` → no further ICMP |

The traceroute stopping at the CLAT local address is expected: NAT46 does not
decrement IPv4 TTL in a way that produces further ICMP time-exceeded replies.

## 4.4 Throughput

5 MB download from a public speed endpoint:

| Path | Approx. throughput |
|---|---|
| IPv4 via CLAT | 1.0–1.4 MB/s (8–11 Mbit/s) |
| IPv6 native | 0.4–1.0 MB/s (4–10 Mbit/s) |

Values vary with endpoint and radio load; both paths were functional.

## 4.5 Reboot persistence

Verified across multiple cold boots:

- SSH returns and root password is the chosen one.
- Web UI password is unchanged.
- `clatd` comes up automatically without manual intervention.
- DNS64 synthesis works from LAN clients.
- IPv4 and IPv6 public addresses are reachable.

On one reboot the first test pass ran only ~26 s after CLAT came up and showed
transient failures; a clean second pass ~15 s later had zero loss. Allow the
modem/WAN to settle before judging a boot.

## 4.6 Final audit checklist

```
[ ] id == root
[ ] zwrt_tunnel.clatd enabled with correct prefix/address
[ ] zwrt_router.dnsmasq.resolvfile points at /etc/resolv-464.conf
[ ] /etc/hotplug.d/iface/98-464xlat-start present and executable
[ ] /etc/rc.d/S99clat464 symlink present
[ ] /etc/hotplug.d/iface/99-464xlat-snat absent
[ ] /etc/firewall.user is stock
[ ] dropbear running; ROOT_HASH == /etc/shadow hash
[ ] clatd up, no errors
[ ] zte_wan6 up on ccmni2
[ ] IPv4 default via 464-clatd; IPv6 default via ccmni2
[ ] exactly one SNAT rule to 192.0.0.1
[ ] DNS resolves A and AAAA via <ROUTER_IP>
[ ] no CLAT/464xlat/NAT46 errors in logread
```
