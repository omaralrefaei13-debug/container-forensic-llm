# Reference paper — what we reproduce and how we differ

Stoyanov, Goldoni, Reber, Hargreaves, Bruno. *Forensic Analysis of Container Snapshot Chains for Post-Event
Reconstruction.* DFRWS USA 2026. (FSC framework + checkpointctl extensions.)

## Their setup vs ours
| item | paper | this project | note |
|---|---|---|---|
| OS | Ubuntu 22.04 | Ubuntu 22.04.5 | ✅ |
| CRI-O | v1.32.12 | v1.32.13 | patch-level difference |
| CRIU | v4.2 | 4.3 | minor-version difference (only 4.3 packaged) |
| Cluster | 2 nodes, 52 cores, 62 GB each | 1 node VM, 4 vCPU, 10 GB | lab scale; affects overhead numbers only |
| Snapshots | **incremental** chain (soft-dirty pages, parent images), SHA-256 hash chain | **full** checkpoints via kubelet API, per-archive SHA-256 in manifest | FSC is not a stock feature; evidence *content* per snapshot is equivalent, size/overhead differ |
| Interval | 2–3 s | 3 s (shortest safe on this host) | ✅ |
| Repetitions | 10 per experiment | ≥5 per (scenario × model) for LLM runs | |
| Ground truth | "deterministic ground-truth event timelines recorded externally" | `scenarios/lib/groundtruth.py` | ✅ same principle |

## Scenarios as described in the paper
- **SQL injection (DSVW).** Blind/boolean SQLi; evidence = a new request-handling thread, an ESTABLISHED TCP
  socket, and the attacker's payload recovered from that thread's memory (Fig. 5). The paper argues payloads stay
  recoverable after transport decryption but does not describe a TLS deployment for this case study.
- **Remote code execution.** Command injection in a web app → reverse shell using netcat; evidence = new
  processes across consecutive snapshots at 2 s intervals (application → shell → attacker commands), command
  strings in memory, outbound socket (Fig. 6).
- **Fileless persistence.** NGINX workload; a task scheduled with `at` runs a base64-decoded, memory-only Python
  payload that is short-lived and leaves no filesystem artifacts, with an outbound HTTP connection; chain of 19
  snapshots over 43 s (~2.4 s interval).

## Gap our thesis addresses (their Limitations section)
"while checkpointctl automates much of the low-level analysis, expert interpretation is still required to
construct high-level narratives and assess intent." — This is the motivation for evaluating LLMs as the
interpretation layer.

Other limitations relevant to our methodology chapter: single-container scope; raw string/byte extraction only
(no language-runtime deserialization); attacker actions that fall entirely between checkpoints are missed.
