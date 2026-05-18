#!/bin/bash
echo "Shutting down all VMs..."
vboxmanage controlvm "VM1-AppServer" acpipowerbutton
vboxmanage controlvm "VM2-Database" acpipowerbutton
vboxmanage controlvm "VM3-Management" acpipowerbutton
vboxmanage controlvm "VM-pfSense" acpipowerbutton
echo "All VMs shutting down gracefully."
