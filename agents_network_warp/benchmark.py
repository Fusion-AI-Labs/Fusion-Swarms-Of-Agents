#!/usr/bin/env python3
"""
Quantum Optimizer Performance Benchmark
Comprehensive speed testing with visualization
"""

import time
import json
import statistics
import concurrent.futures
from datetime import datetime
from typing import List, Dict, Tuple
import urllib.request
import urllib.error
import sys

# Configuration
BASE_URL = "http://localhost:8081"
RESULTS_FILE = f"benchmark_python_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"

# ANSI Colors
class Colors:
    RED = '\033[0;31m'
    GREEN = '\033[0;32m'
    YELLOW = '\033[1;33m'
    BLUE = '\033[0;34m'
    CYAN = '\033[0;36m'
    NC = '\033[0m'

def print_header(text: str):
    print(f"\n{Colors.BLUE}{'='*70}{Colors.NC}")
    print(f"{Colors.BLUE}  {text}{Colors.NC}")
    print(f"{Colors.BLUE}{'='*70}{Colors.NC}\n")

def print_result(name: str, time_ms: float, status: str = "OK"):
    """Print colored result based on performance"""
    if time_ms < 50:
        color = Colors.GREEN
    elif time_ms < 200:
        color = Colors.YELLOW
    else:
        color = Colors.RED
    
    print(f"  {name:40s} {color}{time_ms:8.2f} ms{Colors.NC} ({status})")

def make_request(method: str, endpoint: str, data: dict = None) -> Tuple[float, int, str]:
    """Make HTTP request and return timing info"""
    url = f"{BASE_URL}{endpoint}"
    headers = {"Content-Type": "application/json"}
    
    start_time = time.perf_counter()
    
    try:
        if data:
            import json
            body = json.dumps(data).encode('utf-8')
            req = urllib.request.Request(url, data=body, headers=headers, method=method)
        else:
            req = urllib.request.Request(url, method=method)
        
        with urllib.request.urlopen(req, timeout=30) as response:
            response.read()
            end_time = time.perf_counter()
            elapsed_ms = (end_time - start_time) * 1000
            return elapsed_ms, response.status, "OK"
            
    except urllib.error.HTTPError as e:
        end_time = time.perf_counter()
        elapsed_ms = (end_time - start_time) * 1000
        return elapsed_ms, e.code, "ERROR"
    except Exception as e:
        end_time = time.perf_counter()
        elapsed_ms = (end_time - start_time) * 1000
        return elapsed_ms, 0, str(e)

def benchmark_endpoint(name: str, method: str, endpoint: str, 
                       data: dict = None, iterations: int = 10) -> Dict:
    """Benchmark a single endpoint"""
    print(f"  Testing {name} ({iterations} iterations)...")
    
    times = []
    errors = 0
    
    for i in range(iterations):
        elapsed_ms, status, msg = make_request(method, endpoint, data)
        times.append(elapsed_ms)
        
        if status != 200:
            errors += 1
        
        # Small delay between requests
        time.sleep(0.05)
    
    results = {
        "name": name,
        "endpoint": endpoint,
        "method": method,
        "iterations": iterations,
        "avg_ms": statistics.mean(times),
        "min_ms": min(times),
        "max_ms": max(times),
        "median_ms": statistics.median(times),
        "stdev_ms": statistics.stdev(times) if len(times) > 1 else 0,
        "success_rate": ((iterations - errors) / iterations) * 100
    }
    
    print_result(f"    Average", results["avg_ms"])
    print(f"    Min: {results['min_ms']:.2f}ms, Max: {results['max_ms']:.2f}ms")
    print(f"    Success rate: {results['success_rate']:.1f}%")
    
    return results

def benchmark_cache_performance() -> Dict:
    """Test cache hit vs miss performance"""
    print_header("CACHE PERFORMANCE TEST")
    
    # Cold cache (first request)
    print("  Testing cold cache (uncached)...")
    cold_times = []
    for i in range(3):
        elapsed, _, _ = make_request("POST", "/api/quantum/optimize-tasks", 
                                     {"max_assignments": 10, "skip_cache": True})
        cold_times.append(elapsed)
        time.sleep(0.5)
    
    cold_avg = statistics.mean(cold_times)
    print_result(f"    Cold cache (avg)", cold_avg)
    
    # Warm cache (should be faster)
    print("  Testing warm cache (cached)...")
    warm_times = []
    for i in range(5):
        elapsed, _, _ = make_request("POST", "/api/quantum/optimize-tasks", 
                                     {"max_assignments": 10})
        warm_times.append(elapsed)
    
    warm_avg = statistics.mean(warm_times)
    print_result(f"    Warm cache (avg)", warm_avg)
    
    speedup = cold_avg / warm_avg if warm_avg > 0 else 0
    print(f"\n  {Colors.CYAN}Cache Speedup: {speedup:.1f}x{Colors.NC}")
    print(f"  {Colors.CYAN}Time saved per request: {cold_avg - warm_avg:.2f}ms{Colors.NC}")
    
    return {
        "cold_cache_ms": cold_avg,
        "warm_cache_ms": warm_avg,
        "speedup": speedup,
        "time_saved_ms": cold_avg - warm_avg
    }

def benchmark_optimization_scaling() -> List[Dict]:
    """Test optimization with different sizes"""
    print_header("OPTIMIZATION SCALING TEST")
    
    results = []
    sizes = [5, 10, 20, 50]
    
    for size in sizes:
        print(f"  Testing {size} assignments...")
        times = []
        
        for i in range(3):
            elapsed, _, _ = make_request("POST", "/api/quantum/optimize-tasks",
                                         {"max_assignments": size, "skip_cache": True})
            times.append(elapsed)
            time.sleep(0.5)
        
        avg_time = statistics.mean(times)
        print_result(f"    {size} assignments", avg_time)
        
        results.append({
            "size": size,
            "avg_ms": avg_time,
            "min_ms": min(times),
            "max_ms": max(times)
        })
    
    return results

def benchmark_throughput(endpoint: str, duration: int = 10) -> Dict:
    """Test request throughput"""
    print_header(f"THROUGHPUT TEST: {endpoint}")
    print(f"  Duration: {duration}s")
    
    count = 0
    errors = 0
    start_time = time.time()
    
    while time.time() - start_time < duration:
        try:
            _, status, _ = make_request("GET", endpoint)
            if status == 200:
                count += 1
            else:
                errors += 1
        except:
            errors += 1
    
    elapsed = time.time() - start_time
    rps = count / elapsed
    
    print(f"  Requests: {count}")
    print(f"  Errors: {errors}")
    print(f"  Duration: {elapsed:.1f}s")
    print(f"  {Colors.GREEN}Throughput: {rps:.1f} req/s{Colors.NC}")
    
    return {
        "endpoint": endpoint,
        "duration": duration,
        "requests": count,
        "errors": errors,
        "rps": rps
    }

def benchmark_parallel_requests(endpoint: str, concurrent: int = 10) -> Dict:
    """Test parallel request handling"""
    print_header(f"PARALLEL REQUEST TEST: {endpoint}")
    print(f"  Concurrent requests: {concurrent}")
    
    def make_single_request():
        start = time.perf_counter()
        _, status, _ = make_request("GET", endpoint)
        end = time.perf_counter()
        return (end - start) * 1000, status
    
    start_time = time.time()
    
    with concurrent.futures.ThreadPoolExecutor(max_workers=concurrent) as executor:
        futures = [executor.submit(make_single_request) for _ in range(concurrent)]
        results = [f.result() for f in concurrent.futures.as_completed(futures)]
    
    elapsed = time.time() - start_time
    times = [r[0] for r in results]
    success = sum(1 for r in results if r[1] == 200)
    
    print(f"  Total time: {elapsed:.2f}s")
    print(f"  Average response: {statistics.mean(times):.2f}ms")
    print(f"  Success rate: {success}/{concurrent}")
    print(f"  {Colors.GREEN}Effective throughput: {concurrent/elapsed:.1f} req/s{Colors.NC}")
    
    return {
        "concurrent": concurrent,
        "total_time": elapsed,
        "avg_response_ms": statistics.mean(times),
        "success_rate": success / concurrent * 100
    }

def generate_report(all_results: Dict):
    """Generate and display summary report"""
    print_header("BENCHMARK SUMMARY REPORT")
    
    print(f"{Colors.CYAN}Timestamp:{Colors.NC} {datetime.now().isoformat()}")
    print(f"{Colors.CYAN}Base URL:{Colors.NC} {BASE_URL}")
    print()
    
    # Find fastest and slowest endpoints
    endpoints = all_results.get("endpoints", [])
    if endpoints:
        sorted_by_avg = sorted(endpoints, key=lambda x: x["avg_ms"])
        
        print(f"{Colors.GREEN}FASTEST ENDPOINTS:{Colors.NC}")
        for i, ep in enumerate(sorted_by_avg[:3], 1):
            print(f"  {i}. {ep['name']}: {ep['avg_ms']:.2f}ms")
        
        print()
        print(f"{Colors.YELLOW}SLOWEST ENDPOINTS:{Colors.NC}")
        for i, ep in enumerate(reversed(sorted_by_avg[-3:]), 1):
            print(f"  {i}. {ep['name']}: {ep['avg_ms']:.2f}ms")
    
    # Cache performance
    cache = all_results.get("cache_performance", {})
    if cache:
        print()
        print(f"{Colors.CYAN}CACHE PERFORMANCE:{Colors.NC}")
        print(f"  Cold cache: {cache['cold_cache_ms']:.2f}ms")
        print(f"  Warm cache: {cache['warm_cache_ms']:.2f}ms")
        print(f"  Speedup: {cache['speedup']:.1f}x")
        print(f"  Time saved: {cache['time_saved_ms']:.2f}ms per request")
    
    # Throughput
    throughput = all_results.get("throughput", [])
    if throughput:
        print()
        print(f"{Colors.CYAN}THROUGHPUT:{Colors.NC}")
        for t in throughput:
            print(f"  {t['endpoint']}: {t['rps']:.1f} req/s")
    
    # Save to file
    with open(RESULTS_FILE, 'w') as f:
        json.dump(all_results, f, indent=2)
    
    print()
    print(f"{Colors.GREEN}Full results saved to: {RESULTS_FILE}{Colors.NC}")

def main():
    """Main benchmark execution"""
    print_header("QUANTUM OPTIMIZER PERFORMANCE BENCHMARK")
    print(f"Base URL: {BASE_URL}")
    print(f"Results will be saved to: {RESULTS_FILE}\n")
    
    all_results = {
        "timestamp": datetime.now().isoformat(),
        "base_url": BASE_URL,
        "endpoints": [],
        "cache_performance": {},
        "optimization_scaling": [],
        "throughput": [],
        "parallel": []
    }
    
    # Test 1: Basic endpoints
    print_header("ENDPOINT LATENCY TESTS")
    
    endpoints = [
        ("Health Check", "GET", "/health"),
        ("System Stats", "GET", "/api/quantum/stats"),
        ("Cache Metrics", "GET", "/api/quantum/cache-metrics"),
        ("Real-time Metrics", "GET", "/api/quantum/realtime-metrics"),
        ("Optimization History", "GET", "/api/quantum/history"),
        ("Predict Workload", "GET", "/api/quantum/predict-workload"),
        ("Forecast", "GET", "/api/quantum/forecast"),
    ]
    
    for name, method, endpoint in endpoints:
        result = benchmark_endpoint(name, method, endpoint, iterations=10)
        all_results["endpoints"].append(result)
    
    # Test 2: POST endpoints (fewer iterations due to computation)
    post_endpoints = [
        ("Optimize Tasks", "POST", "/api/quantum/optimize-tasks", {"max_assignments": 10}),
        ("Select Provider", "POST", "/api/quantum/select-provider", {
            "providers": [{"name": "groq", "avg_latency_ms": 50, "cost_per_1k_tokens": 0.001, "success_rate": 0.95}],
            "request_complexity": 0.8,
            "urgency": 0.9
        }),
        ("Pareto Optimize", "POST", "/api/quantum/pareto-optimize", {
            "max_assignments": 5,
            "objectives": ["compatibility", "cost"],
            "weights": [0.7, 0.3]
        }),
    ]
    
    for name, method, endpoint, data in post_endpoints:
        result = benchmark_endpoint(name, method, endpoint, data, iterations=5)
        all_results["endpoints"].append(result)
    
    # Test 3: Cache performance
    cache_results = benchmark_cache_performance()
    all_results["cache_performance"] = cache_results
    
    # Test 4: Optimization scaling
    scaling_results = benchmark_optimization_scaling()
    all_results["optimization_scaling"] = scaling_results
    
    # Test 5: Throughput
    throughput_health = benchmark_throughput("/health", duration=10)
    all_results["throughput"].append(throughput_health)
    
    throughput_stats = benchmark_throughput("/api/quantum/stats", duration=10)
    all_results["throughput"].append(throughput_stats)
    
    # Test 6: Parallel requests
    parallel_result = benchmark_parallel_requests("/health", concurrent=50)
    all_results["parallel"] = parallel_result
    
    # Generate final report
    generate_report(all_results)
    
    print("\n✅ Benchmark complete!\n")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nBenchmark interrupted by user.")
        sys.exit(1)
    except Exception as e:
        print(f"\n{Colors.RED}Error: {e}{Colors.NC}")
        sys.exit(1)
