# Test di Python console
from app.utils.search_engine import SmartSearchEngine
engine = SmartSearchEngine()

# 1. Cek status learning
stats = engine.get_learning_stats()
print("Learning Stats:", stats)

# 2. Test track click (simulasi user mengklik)
engine.track_click("rumah tidak banjir", 1, "test_session_123")

# 3. Lakukan search beberapa kali untuk generate data
for i in range(5):
    result = engine.search("rumah tidak banjir")
    print(f"Search {i+1}: {len(result['results'])} results")

# 4. Cek stats lagi
stats = engine.get_learning_stats()
print("\nUpdated Stats:", stats)

# 5. Test dengan query yang similar
result = engine.search("properti bebas banjir")
print(f"\nSimilar query results: {len(result['results'])}")