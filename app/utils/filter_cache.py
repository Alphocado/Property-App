# app/utils/filter_cache.py
from datetime import datetime, timedelta
import json
from typing import Dict

from app.utils import filter_generator

class FilterCache:
    """Cache untuk filter dinamis"""
    
    def __init__(self):
        self.cache = {}
        self.cache_duration = timedelta(minutes=5)  # Cache 5 menit
    
    def get_filters(self) -> Dict:
        """Get filters from cache or database"""
        cache_key = 'all_filters'
        
        if cache_key in self.cache:
            cached_data, timestamp = self.cache[cache_key]
            if datetime.now() - timestamp < self.cache_duration:
                return cached_data
        
        # Load from database
        filter_generator.load_filters()
        filters = filter_generator.get_filters_for_display()
        
        # Cache the result
        self.cache[cache_key] = (filters, datetime.now())
        
        return filters
    
    def clear_cache(self):
        """Clear all cache"""
        self.cache = {}

# Global cache instance
filter_cache = FilterCache()