# test_ai_search.py
import sys
sys.path.insert(0, '.')

from app import create_app
from app.models import db, Property, AttributeType, PropertyAttribute
from app.utils.search_engine import SmartSearchEngine
import json

app = create_app()

def test_search_queries():
    """Test AI search dengan query spesifik"""
    
    with app.app_context():
        # Inisialisasi search engine
        engine = SmartSearchEngine()
        
        print("=" * 60)
        print("🔍 TESTING AI PROPERTY SEARCH ENGINE")
        print("=" * 60)
        
        # Test queries
        test_cases = [
            {
                "query": "rumah yang aman dan bersih",
                "expected_attributes": {"keamanan": "aman", "lingkungan": "bersih"},
                "description": "Query dengan 2 atribut positif"
            },
            {
                "query": "apartemen tidak berisik",
                "expected_attributes": {"suara": "tenang"},
                "must_not_have": ["suara=berisik"],
                "description": "Query dengan negasi"
            },
            {
                "query": "properti bebas banjir termahal",
                "expected_attributes": {"banjir": "bebas"},
                "description": "Query dengan atribut dan superlative"
            },
            {
                "query": "cari yang lingkungannya bagus",
                "expected_attributes": {"lingkungan": "bersih"},
                "description": "Query dengan semantic mapping"
            },
            {
                "query": "rumah di panakkukang tidak banjir",
                "expected_attributes": {"banjir": "bebas"},
                "expected_location": "panakkukang",
                "description": "Query dengan lokasi dan atribut"
            },
        ]
        
        for test in test_cases:
            print(f"\n📋 Test: {test['description']}")
            print(f"Query: '{test['query']}'")
            
            try:
                # Search
                result = engine.search(test['query'])
                
                # Cek success
                if not result.get('success', False):
                    print(f"❌ ERROR: {result.get('error', 'Unknown error')}")
                    continue
                
                # Parse query untuk debugging
                parsed = result.get('parsed_query', {})
                print(f"Parsed confidence: {parsed.get('confidence', 0):.2f}")
                
                # Tampilkan filters yang dipahami
                filters = parsed.get('filters', {})
                if filters.get('attributes'):
                    print(f"✅ Attributes understood: {filters['attributes']}")
                
                if filters.get('location'):
                    print(f"✅ Location understood: {filters['location']}")
                
                if filters.get('must_not_have'):
                    print(f"✅ Must not have: {filters['must_not_have']}")
                
                # Tampilkan hasil
                print(f"Results found: {result.get('total_results', 0)}")
                
                # Tampilkan properti yang ditemukan
                for i, prop in enumerate(result.get('results', [])[:3]):
                    property_attrs = {a.attribute_type.name: a.value for a in prop.attributes}
                    print(f"  {i+1}. {prop.name} - {prop.location}")
                    print(f"     Price: Rp {prop.price:,}")
                    print(f"     Attributes: {property_attrs}")
                
                # Verifikasi expected attributes
                expected_attrs = test.get('expected_attributes', {})
                if expected_attrs:
                    matched = True
                    for attr_name, expected_value in expected_attrs.items():
                        if attr_name in filters.get('attributes', {}):
                            actual_value = filters['attributes'][attr_name]
                            if actual_value == expected_value:
                                print(f"✅ {attr_name}={expected_value} ✓")
                            else:
                                print(f"❌ {attr_name}: Expected {expected_value}, got {actual_value}")
                                matched = False
                        else:
                            print(f"❌ {attr_name} not found in filters")
                            matched = False
                    
                    if matched:
                        print("🎯 All expected attributes matched!")
                
            except Exception as e:
                print(f"❌ Exception: {str(e)}")
                import traceback
                traceback.print_exc()

def test_semantic_mapping():
    """Test apakah semantic mapping bekerja"""
    
    with app.app_context():
        engine = SmartSearchEngine()
        
        print("\n" + "=" * 60)
        print("🧠 TESTING SEMANTIC MAPPING")
        print("=" * 60)
        
        semantic_tests = [
            ("aman", "keamanan", "aman"),
            ("bersih", "lingkungan", "bersih"),
            ("tidak berisik", "suara", "tenang"),
            ("bebas banjir", "banjir", "bebas"),
            ("lingkungan bagus", "lingkungan", "bersih"),
        ]
        
        for keyword, expected_attr, expected_value in semantic_tests:
            if keyword in engine.semantic_mappings:
                attr, value = engine.semantic_mappings[keyword]
                if attr == expected_attr and value == expected_value:
                    print(f"✅ '{keyword}' → {attr}:{value}")
                else:
                    print(f"❌ '{keyword}' → {attr}:{value} (expected {expected_attr}:{expected_value})")
            else:
                print(f"❌ '{keyword}' not found in semantic mappings")

def check_property_data():
    """Cek data properti yang ada"""
    
    with app.app_context():
        print("\n" + "=" * 60)
        print("📊 PROPERTY DATABASE CHECK")
        print("=" * 60)
        
        properties = Property.query.all()
        print(f"Total properties: {len(properties)}")
        
        for prop in properties[:5]:  # Tampilkan 5 pertama
            print(f"\n🏠 {prop.name}")
            print(f"   Location: {prop.location}")
            print(f"   Price: Rp {prop.price:,}")
            print(f"   Attributes:")
            
            for attr in prop.attributes:
                print(f"     - {attr.attribute_type.display_name}: {attr.value}")

if __name__ == "__main__":
    print("🚀 Starting AI Search Engine Tests...")
    
    # Jalankan tests
    check_property_data()
    test_semantic_mapping()
    test_search_queries()
    
    print("\n" + "=" * 60)
    print("✅ All tests completed!")
    print("=" * 60)