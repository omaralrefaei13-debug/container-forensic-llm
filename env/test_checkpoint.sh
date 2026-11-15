#!/usr/bin/env bash
# Phase 1 exit criterion: checkpoint a running pod through the kubelet API and inspect it.
#   sudo bash env/test_checkpoint.sh
set -euo pipefail
export KUBECONFIG=/etc/kubernetes/admin.conf
NS=default POD=nginx-test CTR=nginx-test   # `kubectl run` names the container after the pod
PKI=/etc/kubernetes/pki

kubectl get pod "$POD" -n "$NS" >/dev/null 2>&1 || kubectl run "$POD" -n "$NS" --image=docker.io/library/nginx:1.27 --restart=Never
kubectl wait --for=condition=Ready "pod/$POD" -n "$NS" --timeout=180s

echo "=== kubelet checkpoint API ==="
# kubelet serves a self-signed cert (-k); the API server's kubelet-client cert authorises the call
curl -sS -k -X POST \
  --cert "$PKI/apiserver-kubelet-client.crt" --key "$PKI/apiserver-kubelet-client.key" \
  "https://127.0.0.1:10250/checkpoint/$NS/$POD/$CTR"
echo

ARCHIVE=$(ls -t /var/lib/kubelet/checkpoints/checkpoint-${POD}_${NS}-${CTR}-*.tar | head -1)
echo "archive: $ARCHIVE ($(du -h "$ARCHIVE" | cut -f1))"

echo "=== checkpointctl show ==="
checkpointctl show "$ARCHIVE"
echo "=== process tree, open files, sockets ==="
checkpointctl inspect "$ARCHIVE" --ps-tree --files --sockets
