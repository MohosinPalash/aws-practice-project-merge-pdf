#!/bin/bash
set -euxo pipefail

# 1 GB swap so k3s fits on a t3.micro
fallocate -l 1G /swapfile
chmod 600 /swapfile
mkswap /swapfile
swapon /swapfile
echo '/swapfile swap swap defaults 0 0' >> /etc/fstab

# Install k3s (single-node Kubernetes). Kubeconfig readable by ssm-user.
curl -sfL https://get.k3s.io | INSTALL_K3S_EXEC="--write-kubeconfig-mode 644" sh -