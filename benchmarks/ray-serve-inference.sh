#!/bin/bash

set -euo pipefail

URL="http://localhost:8001/v1/models/breast-cancer-classifier:predict"
OUTPUT="benchmarks/results/ray-serve-inference.txt"

PAYLOAD='{
  "instances": [
    [17.99, 10.38, 122.8, 1001, 0.1184, 0.2776, 0.3001, 0.1471, 0.2419, 0.07871, 1.095, 0.9053, 8.589, 153.4, 0.006399, 0.04904, 0.05373, 0.01587, 0.03003, 0.006193, 25.38, 17.33, 184.6, 2019, 0.1622, 0.6656, 0.7119, 0.2654, 0.4601, 0.1189]
  ]
}'

mkdir -p benchmarks/results
: > "$OUTPUT"

echo "Ray Serve Kubernetes Inference Benchmark"
echo "Date: $(date)"
echo "Requests: 30 sequential"
echo "----------------------------------------"

for i in $(seq 1 30); do
  RESULT=$(curl --noproxy '*' -sS \
    -o /tmp/ray-response.json \
    -w '%{http_code} %{time_total}' \
    -H "Content-Type: application/json" \
    -d "$PAYLOAD" \
    "$URL")

  STATUS=$(echo "$RESULT" | awk '{print $1}')
  LATENCY=$(echo "$RESULT" | awk '{print $2}')

  if [ "$STATUS" != "200" ]; then
    echo "Request $i failed: HTTP $STATUS"
    cat /tmp/ray-response.json
    exit 1
  fi

  echo "$i $LATENCY" | tee -a "$OUTPUT"
done

echo "----------------------------------------"

awk '
{
  sum += $2
  values[NR] = $2
}
END {
  n = NR
  for (i = 1; i <= n; i++) {
    for (j = i + 1; j <= n; j++) {
      if (values[i] > values[j]) {
        t = values[i]
        values[i] = values[j]
        values[j] = t
      }
    }
  }

  printf "Mean: %.3f ms\n", (sum/n)*1000
  printf "Median: %.3f ms\n", values[int((n+1)/2)]*1000
  printf "P95: %.3f ms\n", values[int((n*0.95)+0.999)]*1000
  printf "Min: %.3f ms\n", values[1]*1000
  printf "Max: %.3f ms\n", values[n]*1000
}' "$OUTPUT" | tee -a "$OUTPUT"

echo "Results saved to $OUTPUT"
