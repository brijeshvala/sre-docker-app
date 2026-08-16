#!/usr/bin/env bash

# Configuration
TARGET_URL="http://localhost:8050"
DURATION=300       # Total run time in seconds (5 minutes)
CONCURRENCY=5      # Number of parallel worker threads
START_TIME=$(date +%s)

echo "=========================================================="
echo " Starting SRE Traffic Load Generator"
echo " Target: $TARGET_URL"
echo " Duration: ${DURATION}s | Concurrency: $CONCURRENCY workers"
echo "=========================================================="

# Worker function to simulate realistic traffic patterns
send_traffic() {
  local worker_id=$1
  while true; do
    CURRENT_TIME=$(date +%s)
    ELAPSED=$((CURRENT_TIME - START_TIME))
    if [ "$ELAPSED" -ge "$DURATION" ]; then
      break
    fi

    # Random selection of request type (0 to 9)
    PATTERN=$((RANDOM % 10))

    case $PATTERN in
      0|1|2|3|4|5|6)
        # 70% Normal Traffic (HTTP 200 OK)
        curl -s -o /dev/null -w "Worker $worker_id | Status: %{http_code} | Latency: %{time_total}s\n" "$TARGET_URL/"
        ;;
      7|8)
        # 20% Non-existent Endpoint (HTTP 404 Not Found)
        curl -s -o /dev/null -w "Worker $worker_id | Status: %{http_code} | Latency: %{time_total}s\n" "$TARGET_URL/non-existent-page-$RANDOM"
        ;;
      9)
        # 10% High-Concurrency Burst (Rapid-fire loop)
        for i in {1..5}; do
          curl -s -o /dev/null -w "Worker $worker_id [BURST] | Status: %{http_code} | Latency: %{time_total}s\n" "$TARGET_URL/"
        done
        ;;
    esac

    # Add a randomized delay between 0.05s and 0.3s
    SLEEP_TIME=$(awk -v min=0.05 -v max=0.3 'BEGIN{srand(); print min+rand()*(max-min)}')
    sleep "$SLEEP_TIME"
  done
}

# Spawn parallel background processes
for ((w=1; w<=CONCURRENCY; w++)); do
  send_traffic "$w" &
done

# Wait for all background workers to complete
wait

echo "=========================================================="
echo " Load testing completed!"
echo " Check Grafana for CPU, RAM, Network, and Latency metrics."
echo "=========================================================="
