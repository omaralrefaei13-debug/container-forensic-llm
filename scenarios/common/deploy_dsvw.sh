#!/usr/bin/env bash
# Deploy DSVW (Damn Small Vulnerable Web, public teaching target) as a pod in the isolated lab cluster.
#   sudo bash scenarios/common/deploy_dsvw.sh
#
# DSVW is pinned to a fixed commit and mounted from a ConfigMap into a pinned python image, so no custom image
# build is needed. The only modification is the listen address (127.0.0.1 -> 0.0.0.0) so other pods in the
# cluster can reach it; this is applied at container start and recorded here.
set -euo pipefail
export KUBECONFIG=/etc/kubernetes/admin.conf

DSVW_COMMIT="9ca3c9acf3defa0a6148d40e5f5cebeb5dcbb908"
IMAGE="docker.io/library/python:3.12-slim"
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
SRC="$ROOT/scenarios/common/dsvw.py"

if [ ! -f "$SRC" ]; then
  curl -fsSL "https://raw.githubusercontent.com/stamparm/DSVW/${DSVW_COMMIT}/dsvw.py" -o "$SRC"
fi
echo "dsvw.py sha256: $(sha256sum "$SRC" | cut -d' ' -f1) (commit ${DSVW_COMMIT})"

kubectl create configmap dsvw-src --from-file=dsvw.py="$SRC" --dry-run=client -o yaml | kubectl apply -f -
kubectl apply -f - <<EOF
apiVersion: v1
kind: Pod
metadata:
  name: dsvw
  labels: {app: dsvw}
spec:
  containers:
  - name: dsvw
    image: ${IMAGE}
    command: ["sh", "-c", "sed 's/\"127.0.0.1\", 65412/\"0.0.0.0\", 65412/' /src/dsvw.py > /app/dsvw.py && cd /app && exec python3 dsvw.py"]
    ports: [{containerPort: 65412}]
    volumeMounts:
    - {name: src, mountPath: /src}
    - {name: app, mountPath: /app}
  volumes:
  - {name: src, configMap: {name: dsvw-src}}
  - {name: app, emptyDir: {}}
---
apiVersion: v1
kind: Service
metadata:
  name: dsvw
spec:
  selector: {app: dsvw}
  ports: [{port: 65412, targetPort: 65412}]
EOF
kubectl wait --for=condition=Ready pod/dsvw --timeout=300s
kubectl get pod dsvw -o wide
echo "image digest: $(kubectl get pod dsvw -o jsonpath='{.status.containerStatuses[0].imageID}')"
