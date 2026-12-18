#!/bin/sh
# Install as /etc/hotplug.d/iface/98-464xlat-start (mode 755).
# Start vendor 464xlat CLAT as soon as the IPv6 WAN is up.
[ "$ACTION" = ifup ] || exit 0
[ "$INTERFACE" = zte_wan6 ] || exit 0
uci show network.clatd >/dev/null 2>&1 && exit 0
logger -t clat464 "hotplug start: zte_wan6 ifup, enabling CLAT"
/sbin/zte_clatd.sh enable >/dev/null 2>&1
logger -t clat464 "hotplug done"
exit 0
