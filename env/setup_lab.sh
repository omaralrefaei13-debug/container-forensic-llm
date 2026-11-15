#!/usr/bin/env bash
# Phase 1: single-node Kubernetes lab with forensic container checkpointing.
# Target: Ubuntu 22.04 LTS. Idempotent: safe to re-run.
#
#   sudo bash env/setup_lab.sh
#
# Pinned versions (change here only; record actuals with env/collect_versions.sh)
set -euo pipefail

K8S_MINOR="v1.32"            # Kubernetes + CRI-O minor (reference paper used CRI-O v1.32.x)
CHECKPOINTCTL_TAG="v1.7.0"
GO_VERSION="1.24.4"          # only used to build checkpointctl

log() { echo -e "\n=== $* ==="; }
export DEBIAN_FRONTEND=noninteractive

log "kernel prerequisites"
swapoff -a
sed -i '/\sswap\s/d' /etc/fstab
cat >/etc/modules-load.d/k8s.conf <<EOF
overlay
br_netfilter
EOF
modprobe overlay
modprobe br_netfilter
cat >/etc/sysctl.d/99-k8s.conf <<EOF
net.bridge.bridge-nf-call-iptables  = 1
net.bridge.bridge-nf-call-ip6tables = 1
net.ipv4.ip_forward                 = 1
EOF
sysctl --system >/dev/null

log "apt repositories"
apt-get update -q
apt-get install -y -q curl gpg ca-certificates software-properties-common git make jq
install -m 0755 -d /etc/apt/keyrings
curl -fsSL "https://pkgs.k8s.io/core:/stable:/${K8S_MINOR}/deb/Release.key" \
  | gpg --dearmor --yes -o /etc/apt/keyrings/kubernetes.gpg
echo "deb [signed-by=/etc/apt/keyrings/kubernetes.gpg] https://pkgs.k8s.io/core:/stable:/${K8S_MINOR}/deb/ /" \
  >/etc/apt/sources.list.d/kubernetes.list
curl -fsSL "https://download.opensuse.org/repositories/isv:/cri-o:/stable:/${K8S_MINOR}/deb/Release.key" \
  | gpg --dearmor --yes -o /etc/apt/keyrings/cri-o.gpg
echo "deb [signed-by=/etc/apt/keyrings/cri-o.gpg] https://download.opensuse.org/repositories/isv:/cri-o:/stable:/${K8S_MINOR}/deb/ /" \
  >/etc/apt/sources.list.d/cri-o.list
add-apt-repository -y ppa:criu/ppa
apt-get update -q

log "install CRI-O, Kubernetes, CRIU"
apt-get install -y -q cri-o kubelet kubeadm kubectl criu
apt-mark hold cri-o kubelet kubeadm kubectl criu

log "enable CRIU support in CRI-O"
cat >/etc/crio/crio.conf.d/90-checkpoint.conf <<EOF
[crio.runtime]
enable_criu_support = true
drop_infra_ctr = false
# runc (unlike crun) reads /etc/criu/runc.conf, needed for tcp-established
default_runtime = "runc"
EOF
# Without tcp-established CRIU refuses to dump any container holding an open TCP connection
# ("Connected TCP socket, consider using --tcp-established option"), i.e. exactly during attack traffic.
# skip-in-flight: a connection still in the listen backlog (not yet accept()ed) otherwise aborts the dump
# ("In-flight connection ... can be ignored with --skip-in-flight"). Such not-yet-accepted connections are
# therefore absent from snapshots; documented as a method limitation.
mkdir -p /etc/criu
printf 'tcp-established\nskip-in-flight\n' >/etc/criu/runc.conf
# CRI-O ships its bridge CNI config disabled; enable it (single node, 10.85.0.0/16)
if [ -f /etc/cni/net.d/10-crio-bridge.conflist.disabled ]; then
  mv /etc/cni/net.d/10-crio-bridge.conflist.disabled /etc/cni/net.d/10-crio-bridge.conflist
fi
systemctl enable --now crio
systemctl restart crio

log "build checkpointctl ${CHECKPOINTCTL_TAG}"
if ! command -v checkpointctl >/dev/null || ! checkpointctl version 2>/dev/null | grep -q "${CHECKPOINTCTL_TAG#v}"; then
  if [ ! -x /usr/local/go/bin/go ] || ! /usr/local/go/bin/go version | grep -q "go${GO_VERSION} "; then
    curl -fsSL "https://go.dev/dl/go${GO_VERSION}.linux-amd64.tar.gz" -o /tmp/go.tgz
    rm -rf /usr/local/go && tar -C /usr/local -xzf /tmp/go.tgz
  fi
  rm -rf /tmp/checkpointctl
  git clone -q --depth 1 --branch "${CHECKPOINTCTL_TAG}" https://github.com/checkpoint-restore/checkpointctl /tmp/checkpointctl
  (cd /tmp/checkpointctl && PATH=/usr/local/go/bin:$PATH make -s && install -m 0755 checkpointctl /usr/local/bin/)
fi

log "kubeadm init (single node)"
if [ ! -f /etc/kubernetes/admin.conf ]; then
  systemctl enable kubelet
  kubeadm init --cri-socket=unix:///var/run/crio/crio.sock --pod-network-cidr=10.85.0.0/16
fi
U="${SUDO_USER:-root}"
H=$(getent passwd "$U" | cut -d: -f6)
mkdir -p "$H/.kube"
cp /etc/kubernetes/admin.conf "$H/.kube/config"
chown "$(id -u "$U"):$(id -g "$U")" "$H/.kube/config"
export KUBECONFIG=/etc/kubernetes/admin.conf
# allow workloads on the single control-plane node
kubectl taint nodes --all node-role.kubernetes.io/control-plane- 2>/dev/null || true
kubectl wait --for=condition=Ready node --all --timeout=180s

log "done"
criu check && echo "criu check: OK"
