#!/usr/bin/env bash
# Deploy the S3 victim pod: a web app holding a session token in memory, with `at`/atd available and
# CAP_SYS_PTRACE so the scheduled fileless payload can read the victim's /proc/<pid>/mem.
#
#   bash scenarios/s3_fileless/deploy.sh
#
# The paper used NGINX as the victim; we use a small Python victim (scenarios/s3_fileless/victim.py) so the
# in-memory secret and request data are explicit. SYS_PTRACE mirrors the paper's ability to read another
# process's address space (documented assumption). `at` is installed at start (pod egress DNS was fixed in the
# lab, see lab notebook) and its spool is initialised; atd is started before the victim becomes PID 1.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"

kubectl create configmap s3-victim --from-file=victim.py="$ROOT/scenarios/s3_fileless/victim.py" \
  --dry-run=client -o yaml | kubectl apply -f - >/dev/null
kubectl delete pod fileless --ignore-not-found --force --grace-period=0 >/dev/null 2>&1 || true
for _ in $(seq 1 30); do kubectl get pod fileless >/dev/null 2>&1 || break; sleep 1; done

kubectl apply -f - >/dev/null <<'EOF'
apiVersion: v1
kind: Pod
metadata:
  name: fileless
  labels: {app: fileless}
spec:
  containers:
  - name: fileless
    image: docker.io/library/python:3.12-slim
    securityContext:
      capabilities: {add: ["SYS_PTRACE"]}
    command:
    - bash
    - -c
    - |
      set -e
      export DEBIAN_FRONTEND=noninteractive
      apt-get update -qq >/dev/null 2>&1
      apt-get install -y -qq at >/dev/null 2>&1
      # shrink the container's writable layer so the checkpoint rootfs-diff (and checkpoint time) stays small
      apt-get clean; rm -rf /var/lib/apt/lists/* /var/cache/apt/* /tmp/* 2>/dev/null || true
      install -d -o daemon -g daemon -m 1770 /var/spool/cron/atjobs /var/spool/cron/atspool
      touch /var/spool/cron/atjobs/.SEQ && chown daemon:daemon /var/spool/cron/atjobs/.SEQ
      atd
      exec python3 /app/victim.py
    volumeMounts:
    - {name: src, mountPath: /app}
  volumes:
  - {name: src, configMap: {name: s3-victim}}
---
apiVersion: v1
kind: Service
metadata: {name: fileless}
spec:
  selector: {app: fileless}
  ports: [{port: 8080, targetPort: 8080}]
EOF
# readiness: the container installs at before serving, so wait for the HTTP port rather than pod Ready alone
kubectl wait --for=condition=Ready pod/fileless --timeout=240s >/dev/null
for _ in $(seq 1 60); do
  kubectl exec fileless -- bash -c 'command -v at >/dev/null && echo -n ""' 2>/dev/null && break || sleep 2
done
echo "fileless victim ready: $(kubectl get pod fileless -o jsonpath='{.status.podIP}') (container $(kubectl get pod fileless -o jsonpath='{.status.containerStatuses[0].containerID}' | sed 's#.*/##' | cut -c1-12))"
