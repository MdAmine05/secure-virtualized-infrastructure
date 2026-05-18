#!/bin/bash
# VM2 iptables rules — defense in depth

# Allow established connections
sudo iptables -A INPUT -m state --state ESTABLISHED,RELATED -j ACCEPT

# Allow loopback
sudo iptables -A INPUT -i lo -j ACCEPT

# Allow SSH from VM3 only
sudo iptables -A INPUT -p tcp --dport 22 -s 192.168.30.10 -j ACCEPT

# Allow PostgreSQL from VM1 only
sudo iptables -A INPUT -p tcp --dport 5432 -s 192.168.10.10 -j ACCEPT

# Drop all other SSH
sudo iptables -A INPUT -p tcp --dport 22 -j DROP

# Log new connections (port scan detection)
sudo iptables -A INPUT -m state --state NEW -j LOG \
  --log-prefix "IPTABLES_NEW: " --log-level 4

# Log SYN scans
sudo iptables -A INPUT -p tcp --tcp-flags ALL SYN \
  -m limit --limit 5/s -j LOG --log-prefix "PORT_SCAN: "

# Save permanently
sudo netfilter-persistent save
