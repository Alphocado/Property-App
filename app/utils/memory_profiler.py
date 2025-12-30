# app/utils/memory_profiler.py
import sys
import tracemalloc
import linecache
from collections import defaultdict

class MemoryProfiler:
    """Simple memory profiler untuk debugging"""
    
    @staticmethod
    def get_memory_snapshot():
        """Take memory snapshot"""
        tracemalloc.start()
        snapshot = tracemalloc.take_snapshot()
        tracemalloc.stop()
        return snapshot
    
    @staticmethod
    def get_top_memory_consumers(top_n: int = 10):
        """Get top memory consuming objects"""
        snapshot = MemoryProfiler.get_memory_snapshot()
        top_stats = snapshot.statistics('lineno')
        
        result = []
        for stat in top_stats[:top_n]:
            result.append({
                'file': stat.traceback[0].filename,
                'line': stat.traceback[0].lineno,
                'size_kb': stat.size / 1024,
                'count': stat.count,
                'traceback': MemoryProfiler._format_traceback(stat.traceback)
            })
        
        return result
    
    @staticmethod
    def _format_traceback(traceback):
        """Format traceback untuk display"""
        lines = []
        for frame in traceback[:5]:  # First 5 frames
            lines.append(f"  File {frame.filename}, line {frame.lineno}")
        
        return "\n".join(lines)
    
    @staticmethod
    def get_memory_diff(snapshot1, snapshot2):
        """Compare two snapshots"""
        stats = snapshot2.compare_to(snapshot1, 'lineno')
        
        diff = defaultdict(float)
        for stat in stats:
            if stat.size_diff > 0:  # Only positive differences
                key = f"{stat.traceback[0].filename}:{stat.traceback[0].lineno}"
                diff[key] += stat.size_diff
        
        # Convert to KB and sort
        sorted_diff = sorted(
            [(k, v / 1024) for k, v in diff.items()],
            key=lambda x: x[1],
            reverse=True
        )
        
        return sorted_diff[:20]  # Top 20 memory increases