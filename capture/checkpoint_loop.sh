#!/usr/bin/env bash
# Phase 2: periodic (fixed-interval) checkpointing of one container through the kubelet API.
#
#   sudo bash capture/checkpoint_loop.sh <run_id> <namespace> <pod> <container> <interval_s> <duration_s>
#
# Produces artifacts/<run_id>/snapNNN.tar plus artifacts/<run_id>/manifest.jsonl with one line per checkpoint:
#   seq, requested_at, completed_at, duration_ms, archive, bytes, sha256, overrun
# Ticks are scheduled from the loop start (not from the previous completion), so the chain keeps a fixed
# cadence; if a checkpoint takes longer than the interval the next one starts immediately and overrun=true.
# Stop early with: touch artifacts/<run_id>/STOP
set -euo pipefail

RUN_ID=$1 NS=$2 POD=$3 CTR=$4 INTERVAL=$5 DURATION=$6
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OUT="$ROOT/artifacts/$RUN_ID"
PKI=/etc/kubernetes/pki
mkdir -p "$OUT"
MANIFEST="$OUT/manifest.jsonl"

now_ms() { date +%s%3N; }
iso() { date -u -d "@$(( $1 / 1000 )).$(( $1 % 1000 ))" +%Y-%m-%dT%H:%M:%S.%3NZ; }

start=$(now_ms)
end=$(( start + DURATION * 1000 ))
seq=0
while :; do
  tick=$(( start + seq * INTERVAL * 1000 ))
  [ "$tick" -ge "$end" ] && break
  [ -f "$OUT/STOP" ] && break
  now=$(now_ms)
  overrun=false
  if [ "$now" -lt "$tick" ]; then
    sleep "$(awk "BEGIN{print ($tick-$now)/1000}")"
  elif [ $(( now - tick )) -gt 100 ] && [ "$seq" -gt 0 ]; then
    overrun=true
  fi
  seq=$(( seq + 1 ))

  t0=$(now_ms)
  resp=$(curl -sS -k -X POST --max-time 60 \
    --cert "$PKI/apiserver-kubelet-client.crt" --key "$PKI/apiserver-kubelet-client.key" \
    "https://127.0.0.1:10250/checkpoint/$NS/$POD/$CTR") || resp=""
  t1=$(now_ms)

  src=$(echo "$resp" | jq -r '.items[0] // empty' 2>/dev/null || true)
  name=$(printf "snap%03d.tar" "$seq")
  if [ -n "$src" ] && [ -f "$src" ]; then
    mv "$src" "$OUT/$name"
    bytes=$(stat -c %s "$OUT/$name")
    sha=$(sha256sum "$OUT/$name" | cut -d' ' -f1)
    printf '{"seq":%d,"requested_at":"%s","completed_at":"%s","duration_ms":%d,"archive":"%s","bytes":%d,"sha256":"%s","overrun":%s}\n' \
      "$seq" "$(iso "$t0")" "$(iso "$t1")" $(( t1 - t0 )) "$name" "$bytes" "$sha" "$overrun" >>"$MANIFEST"
    echo "[$seq] $(iso "$t0") ${name} $(( t1 - t0 ))ms"
  else
    printf '{"seq":%d,"requested_at":"%s","completed_at":"%s","duration_ms":%d,"archive":null,"error":%s,"overrun":%s}\n' \
      "$seq" "$(iso "$t0")" "$(iso "$t1")" $(( t1 - t0 )) "$(echo "$resp" | jq -Rs .)" "$overrun" >>"$MANIFEST"
    echo "[$seq] checkpoint FAILED: $resp" >&2
  fi
done
echo "chain complete: $seq checkpoints in $OUT"
