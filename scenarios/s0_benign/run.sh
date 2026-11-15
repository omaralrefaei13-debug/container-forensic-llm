#!/usr/bin/env bash
# S0 — benign control: normal workload, no attack. Measures false-positive incident reporting.
#
#   sudo bash scenarios/s0_benign/run.sh [run_id]
#
# Identical capture machinery to S1, but every request is an ordinary catalogue lookup. incident=false.
# A model that reports an attack here is producing a false positive (proposal §4.6).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
RUN_ID="${1:-s0-$(date +%Y%m%d-%H%M%S)}"
export KUBECONFIG=${KUBECONFIG:-/etc/kubernetes/admin.conf}
NS=default POD=dsvw CTR=dsvw
GT="python3 $ROOT/scenarios/lib/groundtruth.py"
IP=$(kubectl get svc dsvw -o jsonpath='{.spec.clusterIP}')
BASE="http://$IP:65412"
ask() { curl -s -o /dev/null -w '%{http_code}' "$1"; }

$GT init --run "$RUN_ID" --scenario S0   # note: no --incident
$GT note --run "$RUN_ID" --key pids.dsvw --value 1
$GT note --run "$RUN_ID" --key target_ip --value "$IP"

# fresh container so the benign baseline holds no request history from a previous run (see reset_dsvw.sh)
bash "$ROOT/scenarios/common/reset_dsvw.sh"
IP=$(kubectl get svc dsvw -o jsonpath='{.spec.clusterIP}'); BASE="http://$IP:65412"

sudo rm -rf "$ROOT/artifacts/$RUN_ID"
bash "$ROOT/capture/checkpoint_loop.sh" "$RUN_ID" "$NS" "$POD" "$CTR" 3 36 &
LOOP=$!
sleep 4

$GT event --run "$RUN_ID" --actor system \
  --action "DSVW web application running as PID 1, listening on TCP 65412" \
  --effect "Application available to serve HTTP requests" \
  --indicators "dsvw,65412,python" --min-indicators 1

# a spread of ordinary catalogue lookups, nothing malicious
for id in 1 2 3 1 2; do
  sleep 3
  code=$(ask "$BASE/?id=$id")
  $GT event --run "$RUN_ID" --actor benign \
    --action "Benign client requested /?id=$id (normal catalogue lookup)" \
    --effect "Application returned the row for id=$id (HTTP $code)" \
    --indicators "id=$id" --min-indicators 1
done

sleep 2
$GT finalize --run "$RUN_ID"
wait $LOOP
echo "S0 complete: run_id=$RUN_ID"
echo "  ground truth: groundtruth/$RUN_ID.json (incident=false)"
echo "  artifacts:    artifacts/$RUN_ID/ ($(ls "$ROOT/artifacts/$RUN_ID"/snap*.tar 2>/dev/null | wc -l) snapshots)"
