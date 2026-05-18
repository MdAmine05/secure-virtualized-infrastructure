#!/bin/bash
# Boot all VMs in correct order

echo "[1/4] Starting pfSense..."
vboxmanage startvm "VM-pfSense" --type headless
sleep 30

echo "[2/4] Starting VM3 (Management)..."
vboxmanage startvm "VM3-Management" --type headless
sleep 20

echo "[3/4] Starting VM2 (Database)..."
vboxmanage startvm "VM2-Database" --type headless
sleep 20

echo "[4/4] Starting VM1 (App Server)..."
vboxmanage startvm "VM1-AppServer"

echo ""
echo "All VMs started. Wait 30 seconds then verify:"
echo "  Dashboard: http://localhost:8888"
echo "  Grafana:   http://localhost:3000"
echo "  Vault:     http://localhost:8200"
echo "  pfSense:   http://192.168.100.1"
