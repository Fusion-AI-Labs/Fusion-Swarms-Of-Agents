#!/bin/bash
# Quantum Optimizer Performance Benchmark Suite
# Tests actual response times and throughput

set -e

BASE_URL="${BASE_URL:-http://localhost:8081}"
RESULTS_DIR="${RESULTS_DIR:-./benchmark_results}"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
RESULTS_FILE="$RESULTS_DIR/benchmark_$TIMESTAMP.json"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Create results directory
mkdir -p "$RESULTS_DIR"

# Initialize JSON results
echo "{" > "$RESULTS_FILE"
echo "  \"timestamp\": \"$(date -Iseconds)\"," >> "$RESULTS_FILE"
echo "  \"base_url\": \"$BASE_URL\"," >> "$RESULTS_FILE"
echo "  \"tests\": {" >> "$RESULTS_FILE"

print_header() {
    echo ""
    echo -e "${BLUE}══════════════════════════════════════════════════════════════════${NC}"
    echo -e "${BLUE}  $1${NC}"
    echo -e "${BLUE}══════════════════════════════════════════════════════════════════${NC}"
}

print_result() {
    local name=$1
    local time_ms=$2
    local status=$3
    
    if (( $(echo "$time_ms < 50" | bc -l) )); then
        echo -e "  $name: ${GREEN}${time_ms}ms${NC} ($status)"
    elif (( $(echo "$time_ms < 200" | bc -l) )); then
        echo -e "  $name: ${YELLOW}${time_ms}ms${NC} ($status)"
    else
        echo -e "  $name: ${RED}${time_ms}ms${NC} ($status)"
    fi
}

# Function to measure response time
measure_endpoint() {
    local method=$1
    local endpoint=$2
    local data=$3
    local iterations=${4:-10}
    
    local total_time=0
    local min_time=999999
    local max_time=0
    local success_count=0
    
    echo "  Testing $method $endpoint ($iterations iterations)..."
    
    for i in $(seq 1 $iterations); do
        local start_time=$(date +%s%N)
        
        if [ -n "$data" ]; then
            response=$(curl -s -o /dev/null -w "%{http_code},%{time_total}" \
                -X "$method" \
                -H "Content-Type: application/json" \
                -d "$data" \
                "$BASE_URL$endpoint" 2>/dev/null)
        else
            response=$(curl -s -o /dev/null -w "%{http_code},%{time_total}" \
                -X "$method" \
                "$BASE_URL$endpoint" 2>/dev/null)
        fi
        
        local end_time=$(date +%s%N)
        local http_code=$(echo $response | cut -d',' -f1)
        local curl_time=$(echo $response | cut -d',' -f2)
        
        # Convert to milliseconds
        local time_ms=$(echo "$curl_time * 1000" | bc)
        
        total_time=$(echo "$total_time + $time_ms" | bc)
        
        if (( $(echo "$time_ms < $min_time" | bc -l) )); then
            min_time=$time_ms
        fi
        
        if (( $(echo "$time_ms > $max_time" | bc -l) )); then
            max_time=$time_ms
        fi
        
        if [ "$http_code" = "200" ]; then
            ((success_count++))
        fi
        
        # Small delay between requests
        sleep 0.1
    done
    
    local avg_time=$(echo "scale=2; $total_time / $iterations" | bc)
    local success_rate=$(echo "scale=0; ($success_count / $iterations) * 100" | bc)
    
    echo "    avg: ${avg_time}ms, min: ${min_time}ms, max: ${max_time}ms, success: ${success_rate}%"
    
    # Append to JSON
    echo "    \"$endpoint\": {" >> "$RESULTS_FILE"
    echo "      \"method\": \"$method\"," >> "$RESULTS_FILE"
    echo "      \"iterations\": $iterations," >> "$RESULTS_FILE"
    echo "      \"avg_ms\": $avg_time," >> "$RESULTS_FILE"
    echo "      \"min_ms\": $min_time," >> "$RESULTS_FILE"
    echo "      \"max_ms\": $max_time," >> "$RESULTS_FILE"
    echo "      \"success_rate\": $success_rate" >> "$RESULTS_FILE"
    echo "    }," >> "$RESULTS_FILE"
}

# Function to test throughput
test_throughput() {
    local endpoint=$1
    local data=$2
    local duration=${3:-10}  # seconds
    
    print_header "THROUGHPUT TEST: $endpoint"
    echo "  Duration: ${duration}s"
    
    local count=0
    local start_time=$(date +%s)
    
    while [ $(($(date +%s) - start_time)) -lt $duration ]; do
        if [ -n "$data" ]; then
            curl -s -o /dev/null -X POST -H "Content-Type: application/json" \
                -d "$data" "$BASE_URL$endpoint" &
        else
            curl -s -o /dev/null "$BASE_URL$endpoint" &
        fi
        ((count++))
        
        # Limit concurrent requests
        if [ $((count % 50)) -eq 0 ]; then
            wait
        fi
    done
    
    wait
    
    local end_time=$(date +%s)
    local elapsed=$((end_time - start_time))
    local rps=$(echo "scale=2; $count / $elapsed" | bc)
    
    echo "  Requests: $count"
    echo "  Duration: ${elapsed}s"
    echo -e "  Throughput: ${GREEN}${rps} req/s${NC}"
    
    echo "    \"throughput_$endpoint\": {" >> "$RESULTS_FILE"
    echo "      \"requests\": $count," >> "$RESULTS_FILE"
    echo "      \"duration_s\": $elapsed," >> "$RESULTS_FILE"
    echo "      \"rps\": $rps" >> "$RESULTS_FILE"
    echo "    }," >> "$RESULTS_FILE"
}

# Function to test cache performance
test_cache_performance() {
    print_header "CACHE PERFORMANCE TEST"
    
    echo "  Testing cache hit vs miss..."
    
    # Clear cache by restarting (or use clear endpoint)
    echo "  1. Cold cache (first request)..."
    local cold_start=$(date +%s%N)
    curl -s -o /dev/null -X POST \
        -H "Content-Type: application/json" \
        -d '{"max_assignments":10}' \
        "$BASE_URL/api/quantum/optimize-tasks"
    local cold_end=$(date +%s%N)
    local cold_ms=$(( (cold_end - cold_start) / 1000000 ))
    
    echo "     Cold: ${cold_ms}ms"
    
    # Warm cache (second request should be faster)
    echo "  2. Warm cache (second request)..."
    local warm_start=$(date +%s%N)
    curl -s -o /dev/null -X POST \
        -H "Content-Type: application/json" \
        -d '{"max_assignments":10}' \
        "$BASE_URL/api/quantum/optimize-tasks"
    local warm_end=$(date +%s%N)
    local warm_ms=$(( (warm_end - warm_start) / 1000000 ))
    
    echo "     Warm: ${warm_ms}ms"
    
    if [ $cold_ms -gt 0 ]; then
        local speedup=$(echo "scale=2; $cold_ms / $warm_ms" | bc)
        echo -e "  ${GREEN}Cache Speedup: ${speedup}x${NC}"
    fi
    
    echo "    \"cache_performance\": {" >> "$RESULTS_FILE"
    echo "      \"cold_ms\": $cold_ms," >> "$RESULTS_FILE"
    echo "      \"warm_ms\": $warm_ms," >> "$RESULTS_FILE"
    echo "      \"speedup\": ${speedup:-0}" >> "$RESULTS_FILE"
    echo "    }," >> "$RESULTS_FILE"
}

# Function to test optimization speed
test_optimization_speed() {
    print_header "OPTIMIZATION SPEED TEST"
    
    echo "  Testing different optimization sizes..."
    
    for size in 5 10 20 50; do
        echo "  Testing max_assignments=$size..."
        
        local start=$(date +%s%N)
        curl -s -o /dev/null -X POST \
            -H "Content-Type: application/json" \
            -d "{\"max_assignments\":$size,\"skip_cache\":true}" \
            "$BASE_URL/api/quantum/optimize-tasks"
        local end=$(date +%s%N)
        local ms=$(( (end - start) / 1000000 ))
        
        echo "    $size assignments: ${ms}ms"
        
        echo "    \"opt_size_${size}\": $ms," >> "$RESULTS_FILE"
    done
}

# Main benchmark execution
print_header "QUANTUM OPTIMIZER PERFORMANCE BENCHMARK"
echo "Base URL: $BASE_URL"
echo "Results: $RESULTS_FILE"
echo ""

# Test 1: Health endpoint (baseline)
measure_endpoint "GET" "/health" "" 20

# Test 2: Stats endpoint
measure_endpoint "GET" "/api/quantum/stats" "" 10

# Test 3: Cache metrics
measure_endpoint "GET" "/api/quantum/cache-metrics" "" 10

# Test 4: Real-time metrics
measure_endpoint "GET" "/api/quantum/realtime-metrics" "" 10

# Test 5: History
measure_endpoint "GET" "/api/quantum/history" "" 10

# Test 6: Optimize tasks (POST)
measure_endpoint "POST" "/api/quantum/optimize-tasks" '{"max_assignments":10}' 5

# Test 7: Select provider
measure_endpoint "POST" "/api/quantum/select-provider" \
    '{"providers":[{"name":"groq","avg_latency_ms":50,"cost_per_1k_tokens":0.001,"success_rate":0.95}],"request_complexity":0.8,"urgency":0.9}' 5

# Test 8: Pareto optimize
measure_endpoint "POST" "/api/quantum/pareto-optimize" \
    '{"max_assignments":5,"objectives":["compatibility","cost"],"weights":[0.7,0.3]}' 5

# Test 9: Predict workload
measure_endpoint "GET" "/api/quantum/predict-workload" "" 5

# Test 10: Forecast
measure_endpoint "GET" "/api/quantum/forecast" "" 5

# Cache performance test
test_cache_performance

# Optimization speed test
test_optimization_speed

# Throughput tests
print_header "THROUGHPUT TESTS"
test_throughput "/health" "" 5
test_throughput "/api/quantum/stats" "" 5

# Finalize JSON
echo "    \"completed\": true" >> "$RESULTS_FILE"
echo "  }" >> "$RESULTS_FILE"
echo "}" >> "$RESULTS_FILE"

# Summary
print_header "BENCHMARK COMPLETE"
echo -e "Results saved to: ${GREEN}$RESULTS_FILE${NC}"
echo ""
echo "To view results:"
echo "  cat $RESULTS_FILE | jq ."
echo ""
echo "To compare with previous runs:"
echo "  ls -la $RESULTS_DIR/"
