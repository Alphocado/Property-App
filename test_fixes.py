# test_fixes.py
import sys
sys.path.insert(0, '.')

from app import create_app
from app.utils.search_engine import SmartSearchEngine

app = create_app()

def test_problem_queries():
    """Test khusus untuk query yang bermasalah"""
    
    with app.app_context():
        engine = SmartSearchEngine()
        
        print("=" * 60)
        print("🔧 TESTING FIXED QUERIES")
        print("=" * 60)
        
        problem_queries = [
            ("apartemen tidak berisik", 
             "Harusnya: cari apartemen dengan suara=tenang, atau beri alternatif"),
            
            ("cari yang lingkungannya bagus", 
             "Harusnya: hanya properti dengan lingkungan=bersih"),
            
            ("yg lingkungannya bagus", 
             "Varian: harusnya sama dengan di atas"),
            
            ("apartemen tdk berisik", 
             "Singkatan: harusnya sama"),
        ]
        
        for query, expected in problem_queries:
            print(f"\n📋 Query: '{query}'")
            print(f"   Expected: {expected}")
            
            try:
                # Parse saja dulu
                parsed = engine.parse_natural_language(query)
                print(f"   Parsed filters: {parsed['filters'].get('attributes', {})}")
                print(f"   Confidence: {parsed['confidence']:.2f}")
                
                # Search
                result = engine.search(query)
                print(f"   Results found: {result['total_results']}")
                
                # Tampilkan hasil jika ada
                if result['total_results'] > 0:
                    for i, prop in enumerate(result['results'][:3]):
                        attrs = {a.attribute_type.name: a.value for a in prop.attributes}
                        print(f"   {i+1}. {prop.name}")
                        print(f"      Attributes: {attrs}")
                else:
                    print("   ⚠️ Tidak ada hasil")
                    
            except Exception as e:
                print(f"   ❌ Error: {str(e)}")

if __name__ == "__main__":
    print("🚀 Testing fixes for problem queries...")
    test_problem_queries()
    print("\n✅ Test completed!")