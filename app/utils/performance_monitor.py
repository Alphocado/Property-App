# app/utils/performance_monitor.py
import time
import psutil
import gc
import threading
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from collections import deque, defaultdict
import json
import os

class PerformanceMonitor:
    """Monitor performance metrics untuk optimasi"""
    
    _instance = None
    _lock = threading.Lock()
    
    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if not hasattr(self, 'initialized'):
            self.initialized = True
            self.reset()
    
    def reset(self):
        """Reset semua metrics"""
        # Metrics storage
        self.metrics = {
            'memory': deque(maxlen=1000),  # Last 1000 memory readings
            'response_times': deque(maxlen=1000),
            'search_times': deque(maxlen=500),
            'page_load_times': deque(maxlen=500),
            'cache_hits': deque(maxlen=500),
            'cache_misses': deque(maxlen=500),
            'queries': deque(maxlen=1000),
            'slow_queries': deque(maxlen=100),
        }
        
        # Performance baselines (before optimization)
        self.baselines = {
            'memory_mb': 300.0,  # Baseline: 300MB
            'search_time_ms': 3000.0,  # Baseline: 3 seconds
            'page_load_ms': 1500.0,  # Baseline: 1.5 seconds
            'cache_hit_rate': 0.0,  # Baseline: 0% cache hits
        }
        
        # Timestamps untuk time series
        self.timestamps = deque(maxlen=1000)
        
        # Process info
        self.process = psutil.Process(os.getpid())
        self.start_time = datetime.now()
        
        # Load saved baselines jika ada
        self._load_baselines()
    
    def _load_baselines(self):
        """Load saved baselines dari file"""
        try:
            baselines_file = 'instance/performance_baselines.json'
            if os.path.exists(baselines_file):
                with open(baselines_file, 'r') as f:
                    saved = json.load(f)
                    self.baselines.update(saved)
                    print(f"Loaded baselines: {self.baselines}")
        except Exception as e:
            print(f"Error loading baselines: {e}")
    
    def save_baselines(self):
        """Save current performance sebagai baselines baru"""
        try:
            baselines_file = 'instance/performance_baselines.json'
            os.makedirs('instance', exist_ok=True)
            
            current = self.get_current_metrics()
            self.baselines = {
                'memory_mb': current['memory_mb'],
                'search_time_ms': current['avg_search_ms'],
                'page_load_ms': current['avg_page_load_ms'],
                'cache_hit_rate': current['cache_hit_rate'],
            }
            
            with open(baselines_file, 'w') as f:
                json.dump(self.baselines, f, indent=2)
            
            print(f"Saved new baselines: {self.baselines}")
            return True
        except Exception as e:
            print(f"Error saving baselines: {e}")
            return False
    
    def record_memory(self):
        """Record current memory usage"""
        try:
            memory_mb = self.process.memory_info().rss / 1024 / 1024  # Convert to MB
            self.metrics['memory'].append(memory_mb)
            self.timestamps.append(datetime.now().isoformat())
            return memory_mb
        except:
            return 0.0
    
    def record_response_time(self, endpoint: str, time_ms: float):
        """Record response time untuk endpoint tertentu"""
        self.metrics['response_times'].append({
            'endpoint': endpoint,
            'time_ms': time_ms,
            'timestamp': datetime.now().isoformat()
        })
    
    def record_search_time(self, query: str, time_ms: float, result_count: int, cached: bool = False):
        """Record search performance"""
        self.metrics['search_times'].append({
            'query': query[:100],  # Truncate long queries
            'time_ms': time_ms,
            'result_count': result_count,
            'cached': cached,
            'timestamp': datetime.now().isoformat()
        })
        
        if cached:
            self.metrics['cache_hits'].append(time_ms)
        else:
            self.metrics['cache_misses'].append(time_ms)
    
    def record_page_load(self, page: str, time_ms: float):
        """Record page load time"""
        self.metrics['page_load_times'].append({
            'page': page,
            'time_ms': time_ms,
            'timestamp': datetime.now().isoformat()
        })
    
    def record_query(self, query: str, time_ms: float):
        """Record database query performance"""
        self.metrics['queries'].append({
            'query': query[:200],  # Truncate
            'time_ms': time_ms,
            'timestamp': datetime.now().isoformat()
        })
        
        if time_ms > 100:  # Slow query threshold: 100ms
            self.metrics['slow_queries'].append({
                'query': query[:200],
                'time_ms': time_ms,
                'timestamp': datetime.now().isoformat()
            })
    
    def get_current_metrics(self) -> Dict:
        """Get current performance metrics"""
        # Update memory
        current_memory = self.record_memory()
        
        # Calculate averages
        response_times = [r['time_ms'] for r in self.metrics['response_times'][-100:]]
        search_times = [s['time_ms'] for s in self.metrics['search_times'][-50:]]
        page_load_times = [p['time_ms'] for p in self.metrics['page_load_times'][-50:]]
        
        avg_response = sum(response_times) / len(response_times) if response_times else 0
        avg_search = sum(search_times) / len(search_times) if search_times else 0
        avg_page_load = sum(page_load_times) / len(page_load_times) if page_load_times else 0
        
        # Cache statistics
        total_cache = len(self.metrics['cache_hits']) + len(self.metrics['cache_misses'])
        cache_hit_rate = len(self.metrics['cache_hits']) / total_cache if total_cache > 0 else 0
        
        return {
            'memory_mb': current_memory,
            'avg_response_ms': avg_response,
            'avg_search_ms': avg_search,
            'avg_page_load_ms': avg_page_load,
            'cache_hit_rate': cache_hit_rate,
            'total_queries': len(self.metrics['queries']),
            'slow_queries': len(self.metrics['slow_queries']),
            'uptime_seconds': (datetime.now() - self.start_time).total_seconds(),
            'process_id': os.getpid(),
        }
    
    def get_performance_trends(self, hours: int = 24) -> Dict:
        """Get performance trends untuk charting"""
        # Filter data for last N hours
        cutoff = datetime.now() - timedelta(hours=hours)
        
        # Memory trend
        memory_trend = []
        response_trend = []
        cache_trend = []
        timestamps = []
        
        # Sample data points untuk chart (max 100 points)
        mem_data = list(self.metrics['memory'])
        resp_data = [r['time_ms'] for r in self.metrics['response_times']]
        
        # Take every Nth sample untuk reduce data points
        sample_rate = max(1, len(mem_data) // 100)
        
        for i in range(0, len(mem_data), sample_rate):
            if i < len(mem_data):
                memory_trend.append(mem_data[i])
            
            if i < len(resp_data):
                response_trend.append(resp_data[i])
            
            # Calculate cache hit rate untuk periode ini
            if i < len(self.metrics['cache_hits']):
                hits = list(self.metrics['cache_hits'])[:i+1]
                misses = list(self.metrics['cache_misses'])[:i+1]
                total = len(hits) + len(misses)
                cache_rate = len(hits) / total if total > 0 else 0
                cache_trend.append(cache_rate * 100)
            
            timestamps.append(i)  # Use index as timestamp untuk chart
        
        return {
            'memory': memory_trend[-100:],  # Last 100 points
            'response': response_trend[-100:],
            'cache': cache_trend[-100:],
            'timestamps': timestamps[-100:],
        }
    
    def get_improvement_stats(self) -> Dict:
        """Calculate improvement percentages vs baselines"""
        current = self.get_current_metrics()
        
        improvements = {}
        
        # Memory improvement
        if self.baselines['memory_mb'] > 0:
            mem_improvement = ((self.baselines['memory_mb'] - current['memory_mb']) / 
                             self.baselines['memory_mb'] * 100)
            improvements['memory'] = max(mem_improvement, -100)  # Cap at -100%
        
        # Search time improvement
        if self.baselines['search_time_ms'] > 0:
            search_improvement = ((self.baselines['search_time_ms'] - current['avg_search_ms']) / 
                                self.baselines['search_time_ms'] * 100)
            improvements['search'] = max(search_improvement, -100)
        
        # Page load improvement
        if self.baselines['page_load_ms'] > 0:
            page_improvement = ((self.baselines['page_load_ms'] - current['avg_page_load_ms']) / 
                              self.baselines['page_load_ms'] * 100)
            improvements['page_load'] = max(page_improvement, -100)
        
        # Cache improvement
        cache_improvement = (current['cache_hit_rate'] - self.baselines['cache_hit_rate']) * 100
        improvements['cache'] = cache_improvement
        
        return {
            'improvements': improvements,
            'baselines': self.baselines,
            'current': current,
        }
    
    def run_memory_analysis(self) -> Dict:
        """Run detailed memory analysis"""
        gc.collect()  # Force garbage collection
        
        # Get memory info
        memory_info = self.process.memory_info()
        memory_percent = self.process.memory_percent()
        
        # Get object counts (estimasi)
        objects = []
        for obj in gc.get_objects():
            try:
                objects.append({
                    'type': type(obj).__name__,
                    'size': sys.getsizeof(obj) if hasattr(sys, 'getsizeof') else 0
                })
            except:
                pass
        
        # Group by type
        type_counts = defaultdict(int)
        type_sizes = defaultdict(int)
        
        for obj in objects:
            type_counts[obj['type']] += 1
            type_sizes[obj['type']] += obj['size']
        
        # Sort by size
        sorted_types = sorted(type_sizes.items(), key=lambda x: x[1], reverse=True)[:10]
        
        return {
            'current_memory_mb': memory_info.rss / 1024 / 1024,
            'peak_memory_mb': memory_info.vms / 1024 / 1024 if hasattr(memory_info, 'vms') else 0,
            'memory_percent': memory_percent,
            'total_objects': len(objects),
            'gc_count': gc.get_count(),
            'top_memory_users': [
                {'type': t[0], 'count': type_counts[t[0]], 'size_kb': t[1] / 1024}
                for t in sorted_types
            ]
        }

# Global instance
performance_monitor = PerformanceMonitor()

# Helper functions untuk easy access
def monitor_response(endpoint: str):
    """Decorator untuk monitor response time"""
    def decorator(func):
        def wrapper(*args, **kwargs):
            start_time = time.time()
            result = func(*args, **kwargs)
            elapsed_ms = (time.time() - start_time) * 1000
            performance_monitor.record_response_time(endpoint, elapsed_ms)
            return result
        return wrapper
    return decorator

def monitor_search(query: str):
    """Decorator untuk monitor search performance"""
    def decorator(func):
        def wrapper(*args, **kwargs):
            start_time = time.time()
            result = func(*args, **kwargs)
            elapsed_ms = (time.time() - start_time) * 1000
            
            # Extract result count dari result
            result_count = 0
            cached = False
            
            if isinstance(result, dict):
                result_count = result.get('total_results', 0)
                cached = result.get('cached', False)
            
            performance_monitor.record_search_time(
                query, elapsed_ms, result_count, cached
            )
            
            return result
        return wrapper
    return decorator

def cleanup_memory(self):
    """Cleanup memory untuk reduce usage"""
    import gc
    
    # Force garbage collection
    collected = gc.collect()
    
    # Clear internal caches jika ada
    if hasattr(self, 'query_cache'):
        self.query_cache.clear()
    
    print(f"[MEMORY CLEANUP] GC collected {collected} objects")
    
    # Get current memory
    current_mb = self.process.memory_info().rss / 1024 / 1024
    return current_mb
