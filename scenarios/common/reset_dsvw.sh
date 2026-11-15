#!/usr/bin/env bash
# Restart DSVW into a pristine state (fresh process, empty memory) before a scenario run.
#
# Rationale (important methodological point): the DSVW container runs as a long-lived PID 1. Its process
# memory and the werkzeug access-log buffer persist across scenario runs, so memory captured in a later run
# still contains request strings from an earlier run. For a controlled benign baseline (S0) and for clean
# per-scenario ground truth, each run must start from a freshly started container. This deletes and recreates
# the pod, giving a new container with no prior request history in memory.
#
#   sudo bash scenarios/common/reset_dsvw.sh
set -euo pipefail
export KUBECONFIG=${KUBECONFIG:-/etc/kubernetes/admin.conf}
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"

# force + grace 0: a prior scenario can leave PID 1 blocked in a reverse shell, so a graceful delete would hang
kubectl delete pod dsvw --ignore-not-found --force --grace-period=0 >/dev/null 2>&1 || true
# wait for the name to actually clear before recreating
for _ in $(seq 1 30); do kubectl get pod dsvw >/dev/null 2>&1 || break; sleep 1; done
# recreate just the pod (ConfigMap + Service already exist from deploy_dsvw.sh)
kubectl apply -f - >/dev/null <<EOF
apiVersion: v1
kind: Pod
metadata:
  name: dsvw
  labels: {app: dsvw}
spec:
  containers:
  - name: dsvw
    image: docker.io/library/python:3.12-slim
    command: ["sh", "-c", "sed 's/\"127.0.0.1\", 65412/\"0.0.0.0\", 65412/' /src/dsvw.py > /app/dsvw.py && cd /app && exec python3 dsvw.py"]
    ports: [{containerPort: 65412}]
    volumeMounts:
    - {name: src, mountPath: /src}
    - {name: app, mountPath: /app}
  volumes:
  - {name: src, configMap: {name: dsvw-src}}
  - {name: app, emptyDir: {}}
EOF
kubectl wait --for=condition=Ready pod/dsvw --timeout=180s >/dev/null
# brief settle so the first checkpoint sees a steady-state process
sleep 2
echo "dsvw reset: fresh container $(kubectl get pod dsvw -o jsonpath='{.status.containerStatuses[0].containerID}' | sed 's#.*/##' | cut -c1-12)"
