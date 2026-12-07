#!/usr/bin/env bash
set -euo pipefail

NAME="${1:?Usage: bash benchmarks/inference-1000.sh <name> <url>}"
URL="${2:?Usage: bash benchmarks/inference-1000.sh <name> <url>}"

REQUESTS=1000
OUT="benchmarks/results/${NAME}-inference-1000.txt"
TMP="$(mktemp)"
trap 'rm -f "$TMP"' EXIT

PAYLOAD='{
  "instances": [
    [17.99,10.38,122.8,1001,0.1184,0.2776,0.3001,0.1471,0.2419,0.07871,1.095,0.9053,8.589,153.4,0.006399,0.04904,0.05373,0.01587,0.03003,0.006193,25.38,17.33,184.6,2019,0.1622,0.6656,0.7119,0.2654,0.4601,0.1189]
  ]
}'

mkdir -p benchmarks/results
: > "$OUT"

echo "Framework: $NAME" | tee -a "$OUT"
echo "Timestamp: $(date -Iseconds)" | tee -a "$OUT"
echo "Requests: $REQUESTS sequential" | tee -a "$OUT"
echo "URL: $URL" | tee -a "$OUT"

for i in $(seq 1 "$REQUESTS"); do
  RESULT="$(curl --noproxy '*' -sS \
    -o /dev/null \
    -w '%{http_code} %{time_total}' \
    -H 'Content-Type: application/json' \
    -d "$PAYLOAD" \
    "$URL")"

  STATUS="${RESULT%% *}"
  LATENCY="${RESULT#* }"

  if [[ "$STATUS" != "200" ]]; then
    echo "Request $i failed: HTTP $STATUS" | tee -a "$OUT"
    exit 1
  fi

  printf '%s\n' "$LATENCY" >> "$TMP"
done

python3 - "$TMP" "$OUT" <<'PY'
import sys

src, out = sys.argv[1], sys.argv[2]
values = sorted(float(line.strip()) for line in open(src) if line.strip())
n = len(values)

def percentile(p):
    # Nearest-rank percentile
    return values[max(0, int((p * n + 0.999999999)) - 1)] * 1000

with open(out, "a") as f:
    f.write(f"Successful requests: {n}\n")
    f.write(f"Mean: {sum(values) / n * 1000:.3f} ms\n")
    f.write(f"Median: {percentile(0.50):.3f} ms\n")
    f.write(f"P95: {percentile(0.95):.3f} ms\n")
    f.write(f"P99: {percentile(0.99):.3f} ms\n")
    f.write(f"Min: {values[0] * 1000:.3f} ms\n")
    f.write(f"Max: {values[-1] * 1000:.3f} ms\n")

print(open(out).read())
PY
