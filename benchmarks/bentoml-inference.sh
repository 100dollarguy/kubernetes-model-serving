#!/bin/bash
set -euo pipefail

URL="http://localhost:8002/v1/models/breast-cancer-classifier:predict"

PAYLOAD='{
  "instances": [
    [17.99,10.38,122.8,1001,0.1184,0.2776,0.3001,0.1471,0.2419,0.07871,1.095,0.9053,8.589,153.4,0.006399,0.04904,0.05373,0.01587,0.03003,0.006193,25.38,17.33,184.6,2019,0.1622,0.6656,0.7119,0.2654,0.4601,0.1189]
  ]
}'

echo "BentoML inference benchmark"
echo "Timestamp: $(date -Iseconds)"
echo

for i in $(seq 1 30); do
  curl --noproxy '*' -sS -o /dev/null \
    -H "Content-Type: application/json" \
    -d "$PAYLOAD" \
    -w "Request $i: %{time_total}s\n" \
    "$URL"
done
