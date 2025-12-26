# test_all_queries.py
import sys
sys.path.insert(0, '.')

from app import create_app
from app.utils.search_engine import SmartSearchEngine

app = create_app()

def test_all_queries():
    """Test semua query penting"""
    
    with app.app_context():
        engine = SmartSearchEngine()
        
        print("=" * 60)
        print("🧪 TEST ALL CRITICAL QUERIES")
        print("=" * 60)
        
        test_cases = [
            ("rumah aman dan bersih", 2, "rumah dengan keamanan=aman & lingkungan=bersih"),
            ("apartemen tidak berisik", 3, "properti dengan suara=tenang"),
            ("properti bebas banjir termahal", 2, "properti banjir=bebas diurut harga"),
            ("cari yang lingkungannya bagus", 3, "properti lingkungan=bersih"),
            ("rumah tidak banjir", 2, "rumah banjir=bebas"),
            ("properti tenang", 4, "properti suara=tenang"),
            ("apartemen murah", 1, "apartemen termurah"),
        ]
        
        all_passed = True
        
        for query, expected_min, description in test_cases:
            print(f"\n📋 Query: '{query}'")
            print(f"   Expected: {description}")
            
            try:
                result = engine.search(query)
                
                if not result.get('success', False):
                    print(f"   ❌ ERROR: {result.get('error', 'Unknown')}")
                    all_passed = False
                    continue
                
                actual_count = result['total_results']
                confidence = result['parsed_query'].get('confidence', 0)
                
                print(f"   Results: {actual_count} (confidence: {confidence:.2f})")
                
                # Check if meets minimum expectation
                if actual_count >= expected_min:
                    print(f"   ✅ PASS: Found {actual_count} properties (expected min {expected_min})")
                    
                    # Show top 2 results
                    for i, prop in enumerate(result['results'][:2]):
                        attrs = {a.attribute_type.name: a.value for a in prop.attributes}
                        print(f"     {i+1}. {prop.name[:30]}... - {prop.price:,}")
                else:
                    print(f"   ❌ FAIL: Only {actual_count} properties (expected min {expected_min})")
                    all_passed = False
                    
            except Exception as e:
                print(f"   ❌ EXCEPTION: {str(e)}")
                all_passed = False
        
        print("\n" + "=" * 60)
        if all_passed:
            print("🎉 ALL TESTS PASSED!")
        else:
            print("⚠️ SOME TESTS FAILED")
        print("=" * 60)

if __name__ == "__main__":
    print("🚀 Comprehensive query testing...")
    test_all_queries()