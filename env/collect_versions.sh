#!/usr/bin/env bash
# Print the exact versions of everything in the lab, in env/versions.lock format.
#   sudo bash env/collect_versions.sh > env/versions.lock
set -u
first() { "$@" 2>/dev/null | head -1; }
L=/usr/libexec/crio

echo "# generated $(date -u +%Y-%m-%dT%H:%M:%SZ) on $(hostname) by env/collect_versions.sh"
echo "guest_os=$(lsb_release -ds)"
echo "kernel=$(uname -r)"
echo "cri_o=$(first crio --version | awk '{print $3}')"
echo "cri_o_default_runtime=$(grep -h '^default_runtime' /etc/crio/crio.conf.d/* 2>/dev/null | tail -1 | cut -d'"' -f2)"
echo "conmon=$(first $L/conmon --version | awk '{print $3}')"
echo "crun=$(first $L/crun --version | awk '{print $3}')"
echo "runc=$(first $L/runc --version | awk '{print $3}')"
echo "kubernetes=$(first kubelet --version | awk '{print $2}')"
echo "criu=$(first criu --version | awk '{print $2}')"
echo "criu_package=$(dpkg-query -W -f='${Version}' criu 2>/dev/null) (provides crit)"
echo "checkpointctl=$(first checkpointctl --version | awk '{print $3}')"
echo "python=$(first python3 --version | awk '{print $2}')"
