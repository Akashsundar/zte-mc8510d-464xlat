#!/bin/sh /etc/rc.common
# Install as /etc/init.d/clat464 (mode 755), enabled as /etc/rc.d/S99clat464.
# Fallback only. CLAT normally starts from the zte_wan6 ifup hotplug.
START=99
STOP=10

start() {
	ifstatus clatd 2>/dev/null | grep -q '"up": true' && exit 0
	if ifstatus zte_wan6 2>/dev/null | grep -q '"up": true'; then
		logger -t clat464 "S99 fallback: enabling CLAT"
		/sbin/zte_clatd.sh enable >/dev/null 2>&1
	fi
}

stop() {
	:
}
