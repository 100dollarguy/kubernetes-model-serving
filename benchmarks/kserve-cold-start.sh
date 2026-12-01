#!/bin/bash
set -euo pipefail

NAMESPACE="kserve"
SELECTOR="serving.kserve.io/inferenceservice=breast-cancer-classifier"

OLD_POD=$(kubectl get pods -n "$NAMESPACE" \
  -l "$SELECTOR" \
  -o jsonpath='{.items[0].metadata.name}')

echo "Old predictor: $OLD_POD"

START=$(python3 -c 'import time; print(time.time_ns())')

kubectl delete pod "$OLD_POD" -n "$NAMESPACE" --wait=true

NEW_POD=""

for i in $(seq 1 60); do
  NEW_POD=$(kubectl get pods -n "$NAMESPACE" \
    -l "$SELECTOR" \
    -o jsonpath='{.items[0].metadata.name}' 2>/dev/null || true)

  if [[ -n "$NEW_POD" && "$NEW_POD" != "$OLD_POD" ]]; then
    break
  fi

  sleep 1
done

if [[ -z "$NEW_POD" || "$NEW_POD" == "$OLD_POD" ]]; then
  echo "ERROR: Replacement pod was not created."
  exit 1
fi

echo "Replacement predictor: $NEW_POD"

kubectl wait -n "$NAMESPACE" \
  --for=condition=Ready "pod/$NEW_POD" \
  --timeout=180s

END=$(python3 -c 'import time; print(time.time_ns())')

python3 - "$START" "$END" "$OLD_POD" "$NEW_POD" <<'PY'
import sys
start, end = int(sys.argv[1]), int(sys.argv[2])
print(f"Cold-start duration: {(end-start)/1e9:.3f} seconds")
print(f"Old pod: {sys.argv[3]}")
print(f"New pod: {sys.argv[4]}")
PY
