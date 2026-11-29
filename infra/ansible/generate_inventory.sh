#!/usr/bin/env bash
set -euo pipefail
IP=$(terraform -chdir=infra/terraform output -raw instance_public_ip)
printf "[machine_doctor]\n%s ansible_user=ubuntu ansible_ssh_private_key_file=~/.ssh/machine-doctor-key ansible_ssh_common_args='-o StrictHostKeyChecking=no'\n" "$IP" > infra/ansible/inventory.ini
echo "Generated infra/ansible/inventory.ini for $IP"
