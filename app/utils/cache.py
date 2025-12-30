# app/utils/cache.py
"""
Simple in-memory cache untuk laptop kentang
Optimized untuk low memory usage
"""
import time
import json
import hashlib
from typing import Any, Optional, Dict, List
import threading
from datetime import datetime, timedelta
import sys

class SimpleCache:
    """Simple thread-safe in-memory cache untuk performance optimasi"""
    
    def __init__(self, max_size: int = 100, default_ttl: int = 300):
        """
        Initialize cache
        
        Args:
            max_size: Maximum items in cache (default: 100)
            default_ttl: Default time-to-live in seconds (default: 300 = 5 menit)
        """
        self.cache = {}
        self.access_times = {}
        self.creation_times = {}
        self.hit_count = 0
        self.miss_count = 0
        self.max_size = max_size
        self.default_ttl = default_ttl
        self.lock = threading.RLock()  # Thread-safe lock
        
        # Statistics
        self.stats = {
            'total_sets': 0,
            'total_gets': 0,
            'total_hits': 0,
            'total_misses': 0,
            'total_evictions': 0,
            'start_time': time.time()
        }
    
    def get(self, key: str) -> Optional[Any]:
        """
        Get item from cache
        
        Args:
            key: Cache key
            
        Returns:
            Cached value or None if not found/expired
        """
        with self.lock:
            self.stats['total_gets'] += 1
            
            if key in self.cache:
                value, expiry = self.cache[key]
                
                # Check if expired
                if expiry > time.time():
                    # Update access time (LRU)
                    self.access_times[key] = time.time()
                    self.hit_count += 1
                    self.stats['total_hits'] += 1
                    return value
                else:
                    # Expired, remove
                    self.delete(key)
            
            self.miss_count += 1
            self.stats['total_misses'] += 1
            return None
    
    def set(self, key: str, value: Any, ttl: Optional[int] = None) -> None:
        """
        Set item in cache
        
        Args:
            key: Cache key
            value: Value to cache (must be serializable)
            ttl: Time-to-live in seconds (default: self.default_ttl)
        """
        with self.lock:
            # Jika cache penuh, evict least recently used
            if len(self.cache) >= self.max_size:
                self._evict_oldest()
            
            expiry = time.time() + (ttl if ttl is not None else self.default_ttl)
            self.cache[key] = (value, expiry)
            self.access_times[key] = time.time()
            self.creation_times[key] = time.time()
            
            self.stats['total_sets'] += 1
    
    def delete(self, key: str) -> None:
        """Delete item from cache"""
        with self.lock:
            if key in self.cache:
                del self.cache[key]
            if key in self.access_times:
                del self.access_times[key]
            if key in self.creation_times:
                del self.creation_times[key]
    
    def clear(self) -> None:
        """Clear all cache"""
        with self.lock:
            self.cache.clear()
            self.access_times.clear()
            self.creation_times.clear()
            self.hit_count = 0
            self.miss_count = 0
    
    def _evict_oldest(self) -> None:
        """Evict least recently used item"""
        with self.lock:
            if not self.access_times:
                return
            
            # Find least recently used
            oldest_key = min(self.access_times, key=self.access_times.get)
            self.delete(oldest_key)
            self.stats['total_evictions'] += 1
    
    def cleanup(self) -> int:
        """
        Clean up expired items
        
        Returns:
            Number of items cleaned up
        """
        with self.lock:
            expired_keys = []
            current_time = time.time()
            
            for key, (value, expiry) in self.cache.items():
                if expiry <= current_time:
                    expired_keys.append(key)
            
            for key in expired_keys:
                self.delete(key)
            
            return len(expired_keys)
    
    def get_stats(self) -> Dict:
        """
        Get cache statistics
        
        Returns:
            Dictionary dengan stats
        """
        with self.lock:
            total_gets = self.stats['total_gets']
            hit_rate = self.hit_count / total_gets if total_gets > 0 else 0
            
            # Calculate memory usage (estimate)
            total_size = 0
            for key, (value, expiry) in self.cache.items():
                total_size += sys.getsizeof(key) if hasattr(sys, 'getsizeof') else len(str(key))
                total_size += sys.getsizeof(value) if hasattr(sys, 'getsizeof') else len(str(value))
            
            # Find most accessed key
            most_accessed = None
            if self.access_times:
                most_accessed = max(self.access_times, key=self.access_times.get)
            
            # Find newest and oldest
            newest = max(self.creation_times.values()) if self.creation_times else 0
            oldest = min(self.creation_times.values()) if self.creation_times else 0
            
            return {
                'size': len(self.cache),
                'max_size': self.max_size,
                'memory_kb': total_size / 1024,
                'hit_rate': hit_rate,
                'hit_count': self.hit_count,
                'miss_count': self.miss_count,
                'total_gets': total_gets,
                'total_sets': self.stats['total_sets'],
                'total_evictions': self.stats['total_evictions'],
                'avg_load_time_ms': 0,  # Will be updated by monitor
                'most_used_key': most_accessed,
                'uptime_seconds': time.time() - self.stats['start_time'],
                'newest_item_age': time.time() - newest if newest > 0 else 0,
                'oldest_item_age': time.time() - oldest if oldest > 0 else 0
            }
    
    def get_all_keys(self) -> List[str]:
        """Get all cache keys (for debugging)"""
        with self.lock:
            return list(self.cache.keys())
    
    def __contains__(self, key: str) -> bool:
        """Check if key exists in cache (and not expired)"""
        with self.lock:
            if key not in self.cache:
                return False
            
            value, expiry = self.cache[key]
            return expiry > time.time()
    
    def __len__(self) -> int:
        """Get number of items in cache"""
        with self.lock:
            return len(self.cache)


class SearchCache(SimpleCache):
    """Specialized cache untuk search results"""
    
    def __init__(self, max_size: int = 50, default_ttl: int = 600):
        """
        Initialize search cache
        
        Args:
            max_size: Maximum search results to cache (default: 50)
            default_ttl: TTL untuk search results (default: 600 = 10 menit)
        """
        super().__init__(max_size=max_size, default_ttl=default_ttl)
    
    def get_search_result(self, query: str, limit: int = 50) -> Optional[Any]:
        """
        Get cached search result
        
        Args:
            query: Search query
            limit: Result limit
            
        Returns:
            Cached result or None
        """
        cache_key = self._generate_key(query, limit)
        return self.get(cache_key)
    
    def set_search_result(self, query: str, result: Any, limit: int = 50, ttl: Optional[int] = None) -> None:
        """
        Cache search result
        
        Args:
            query: Search query
            result: Search result to cache
            limit: Result limit
            ttl: Time-to-live in seconds
        """
        cache_key = self._generate_key(query, limit)
        self.set(cache_key, result, ttl)
    
    def _generate_key(self, query: str, limit: int) -> str:
        """
        Generate cache key dari query
        
        Args:
            query: Search query
            limit: Result limit
            
        Returns:
            Cache key string
        """
        # Normalize query untuk consistency
        normalized = query.lower().strip()
        key_string = f"{normalized}:{limit}"
        
        # Gunakan hash untuk key yang konsisten
        return f"search:{hashlib.md5(key_string.encode()).hexdigest()}"
    
    def get_popular_searches(self, top_n: int = 10) -> List[Dict]:
        """
        Get most popular searches berdasarkan hit count
        
        Args:
            top_n: Number of top searches to return
            
        Returns:
            List of popular searches
        """
        with self.lock:
            # Sort by access time (most recent first)
            sorted_keys = sorted(
                self.access_times.items(),
                key=lambda x: x[1],
                reverse=True
            )[:top_n]
            
            result = []
            for key, last_access in sorted_keys:
                if key in self.cache:
                    value, expiry = self.cache[key]
                    result.append({
                        'key': key,
                        'last_access': datetime.fromtimestamp(last_access).isoformat(),
                        'expires': datetime.fromtimestamp(expiry).isoformat(),
                        'age_seconds': time.time() - last_access
                    })
            
            return result


class ViewCache(SimpleCache):
    """Specialized cache untuk view/rendered content"""
    
    def __init__(self, max_size: int = 30, default_ttl: int = 300):
        """
        Initialize view cache
        
        Args:
            max_size: Maximum views to cache (default: 30)
            default_ttl: TTL untuk views (default: 300 = 5 menit)
        """
        super().__init__(max_size=max_size, default_ttl=default_ttl)
    
    def get_view(self, view_name: str, params: Dict = None) -> Optional[Any]:
        """
        Get cached view
        
        Args:
            view_name: Name of the view/template
            params: View parameters
            
        Returns:
            Cached view or None
        """
        cache_key = self._generate_key(view_name, params)
        return self.get(cache_key)
    
    def set_view(self, view_name: str, content: Any, params: Dict = None, ttl: Optional[int] = None) -> None:
        """
        Cache view content
        
        Args:
            view_name: Name of the view/template
            content: Rendered content
            params: View parameters
            ttl: Time-to-live in seconds
        """
        cache_key = self._generate_key(view_name, params)
        self.set(cache_key, content, ttl)
    
    def _generate_key(self, view_name: str, params: Dict = None) -> str:
        """
        Generate cache key untuk view
        
        Args:
            view_name: Name of the view
            params: View parameters
            
        Returns:
            Cache key string
        """
        if params is None:
            params = {}
        
        # Sort params untuk consistency
        sorted_params = sorted(params.items())
        param_str = json.dumps(sorted_params, sort_keys=True)
        
        key_string = f"{view_name}:{param_str}"
        return f"view:{hashlib.md5(key_string.encode()).hexdigest()}"


# Global cache instances
search_cache = SearchCache(max_size=50, default_ttl=600)  # 10 menit
view_cache = ViewCache(max_size=30, default_ttl=300)      # 5 menit

# Alias untuk backward compatibility
cache = search_cache

# Auto-cleanup thread
def cleanup_thread():
    """Background thread untuk cleanup cache otomatis"""
    while True:
        try:
            time.sleep(60)  # Run setiap 1 menit
            expired_search = search_cache.cleanup()
            expired_view = view_cache.cleanup()
            
            if expired_search > 0 or expired_view > 0:
                print(f"[CACHE CLEANUP] Removed {expired_search} search items, {expired_view} view items")
        except Exception as e:
            print(f"[CACHE CLEANUP ERROR] {e}")
            time.sleep(300)  # Wait longer jika error

# Start cleanup thread (hanya sekali)
cleanup_started = False
if not cleanup_started:
    try:
        thread = threading.Thread(target=cleanup_thread, daemon=True)
        thread.start()
        cleanup_started = True
        print("[CACHE] Auto-cleanup thread started")
    except Exception as e:
        print(f"[CACHE] Failed to start cleanup thread: {e}")

# Helper functions
def clear_all_caches():
    """Clear semua cache instances"""
    search_cache.clear()
    view_cache.clear()
    print("[CACHE] All caches cleared")

def get_cache_stats_all():
    """Get stats dari semua cache instances"""
    return {
        'search_cache': search_cache.get_stats(),
        'view_cache': view_cache.get_stats()
    }