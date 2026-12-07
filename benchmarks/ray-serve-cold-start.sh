#!/bin/bash

set -euo pipefail

NAMESPACE="ray-serve"
CLUSTER=$(kubectl get rayservice breast-cancer-ray -n "$NAMESPACE" \
  -o jsonpath='{.status.activeServiceStatus.rayClusterName}')
if [ -z "$CLUSTER" ]; then
  echo "Could not determine the active Ray cluster" >&2
  exit 1
fi
POD=$(kubectl get pods -n "$NAMESPACE" \
  -l ray.io/cluster=${CLUSTER},ray.io/node-type=head \
  -o jsonpath='{.items[0].metadata.name}')

echo "Ray Serve cold-start replacement benchmark"
echo "Pod: $POD"
echo "Start: $(date)"

START=$(date +%s)

kubectl delete pod "$POD" -n "$NAMESPACE"

while true; do
  NEW_POD=$(kubectl get pods -n "$NAMESPACE" \
    -l ray.io/cluster=${CLUSTER},ray.io/node-type=head \
    -o jsonpath='{.items[0].metadata.name}' 2>/dev/null || true)

  if [ -n "$NEW_POD" ]; then
    READY=$(kubectl get pod "$NEW_POD" -n "$NAMESPACE" \
      -o jsonpath='{.status.containerStatuses[0].ready}' 2>/dev/null || true)

    if [ "$READY" = "true" ]; then
      END=$(date +%s)
      ELAPSED=$((END - START))

      echo "Replacement pod: $NEW_POD"
      echo "Ready: $(date)"
      echo "Cold-start replacement time: ${ELAPSED}s"

      mkdir -p benchmarks/results
      {
        echo "Ray Serve pod replacement benchmark"
        echo "Date: $(date)"
        echo "Old pod: $POD"
        echo "New pod: $NEW_POD"
        echo "Replacement time: ${ELAPSED}s"
        echo "Image: cached"
      } | tee benchmarks/results/ray-serve-cold-start.txt

      exit 0
    fi
  fi

  sleep 1
done
