#!/usr/bin/env bash
set -euo pipefail

# Minimal bootstrap so Ansible can connect and configure the host cleanly
export DEBIAN_FRONTEND=noninteractive

hostnamectl set-hostname "${project_name}-${environment}"

apt-get update -y
apt-get install -y python3 python3-apt curl ca-certificates

mkdir -p /opt/cloudpilot
chmod 0755 /opt/cloudpilot
