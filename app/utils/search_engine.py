# app/utils/search_engine.py - PATTERN-BASED VERSION
import re
import json
import random
from datetime import datetime
import Levenshtein
from typing import Dict, List, Tuple, Optional, Callable
from app.models import db, Property, AttributeType, PropertyAttribute, SearchHistory

class SmartSearchEngine:
    def __init__(self):
        self.threshold = 85
        self.pattern_handlers = []  # List of (pattern, handler_function)
        self.semantic_mappings = {}
        self.search_history = []
        self._load_data()
        self._register_pattern_handlers()  # Register all patterns
    
    def _load_data(self):
        """Load semua data yang diperlukan untuk pencarian"""
        try:
            self.attribute_types = {at.name: at for at in AttributeType.query.all()}
            self._load_default_synonyms()
            self._load_semantic_mappings()
            self._load_search_history()
        except Exception as e:
            print(f"Error loading data: {e}")
            self.attribute_types = {}
            self.default_synonyms = {}
            self.semantic_mappings = {}
            self.search_history = []
    
    def _load_default_synonyms(self):
        """Sinonim default untuk bahasa Indonesia property"""
        self.default_synonyms = {
            'banjir': ['air', 'genangan', 'kebanjiran', 'terendam'],
            'tidak banjir': ['bebas banjir', 'aman banjir', 'kering'],
            'rawan banjir': ['sering banjir', 'langganan banjir'],
            
            'tenang': ['sepi', 'sunyi', 'adem', 'tidak berisik'],
            'berisik': ['ramai', 'bising', 'hiruk pikuk'],
            
            'makassar': ['makasar', 'mks'],
            'panakkukang': ['panakukang', 'pnk'],
            'btp': ['batua', 'tanjung batu'],
            
            'bersih': ['rapi', 'terawat', 'indah', 'asri'],
            'kotor': ['kumuh', 'jorok', 'berantakan'],
        }
        
        self.negations = ['tidak', 'bukan', 'jangan', 'tanpa', 'anti']
        self.comparators = {
            'kurang': '<', 'lebih': '>', 'dibawah': '<', 'diatas': '>',
            'sekitar': '≈', 'max': '<=', 'min': '>=',
            'termahal': 'top_price', 'termurah': 'bottom_price'
        }
    
    def _load_semantic_mappings(self):
        """Load mapping kata sifat ke atribut spesifik"""
        self.semantic_mappings = {
            # Keamanan
            'aman': ('keamanan', 'aman'),
            'aman sekali': ('keamanan', 'aman'),
            'sangat aman': ('keamanan', 'aman'),
            'keamanan tinggi': ('keamanan', 'aman'),
            
            # Lingkungan
            'bersih': ('lingkungan', 'bersih'),
            'bersih sekali': ('lingkungan', 'bersih'),
            'sangat bersih': ('lingkungan', 'bersih'),
            'lingkungan bagus': ('lingkungan', 'bersih'),
            'lingkungan baik': ('lingkungan', 'bersih'),
            'lingkungan indah': ('lingkungan', 'bersih'),
            'bagus': ('lingkungan', 'bersih'),
            'yang bagus': ('lingkungan', 'bersih'),
            'yg bagus': ('lingkungan', 'bersih'),
            'lingkungannya': ('lingkungan', 'bersih'),
            'kondisi bagus': ('lingkungan', 'bersih'),
            
            # Suara
            'tenang': ('suara', 'tenang'),
            'sunyi': ('suara', 'tenang'),
            'sepi': ('suara', 'tenang'),
            'tidak berisik': ('suara', 'tenang'),
            'anti bising': ('suara', 'tenang'),
            'tidak bising': ('suara', 'tenang'),
            'tdk berisik': ('suara', 'tenang'),
            
            'berisik': ('suara', 'berisik'),
            'ramai': ('suara', 'berisik'),
            'bising': ('suara', 'berisik'),
            
            # Banjir
            'bebas banjir': ('banjir', 'bebas'),
            'tidak banjir': ('banjir', 'bebas'),
            'aman banjir': ('banjir', 'bebas'),
            'anti banjir': ('banjir', 'bebas'),
            
            'rawan banjir': ('banjir', 'rawan'),
            'sering banjir': ('banjir', 'rawan'),
            'daerah banjir': ('banjir', 'rawan'),
        }
    
    def _load_search_history(self):
        """Load recent search history untuk pembelajaran"""
        try:
            recent_searches = SearchHistory.query.order_by(
                SearchHistory.searched_at.desc()
            ).limit(50).all()
            self.search_history = [sh.query for sh in recent_searches if sh.query]
        except:
            self.search_history = []
    
    def _register_pattern_handlers(self):
        """Daftarkan semua pattern handler - INI INTINYA!"""
        # Pattern 1: "apartemen tidak berisik" dan variasi
        self._register_pattern(
            pattern=r'(apartemen|apt)\s+(tidak|tdk|anti)\s+(berisik|bising|ramai)',
            handler=self._handle_apartment_not_noisy,
            priority=1
        )
        
        # Pattern 2: "lingkungan bagus", "cari yang lingkungannya bagus"
        self._register_pattern(
            pattern=r'(lingkungannya|lingkungan|kondisi)\s+(bagus|baik|indah|asri|nyaman|rapi)',
            handler=self._handle_good_environment,
            priority=1
        )
        
        # Pattern 3: "rumah yang aman dan bersih" (multiple attributes dengan "dan")
        self._register_pattern(
            pattern=r'(rumah|apartemen|properti|property)\s+(yang\s+)?(\w+)\s+dan\s+(\w+)',
            handler=self._handle_multiple_attributes,
            priority=1
        )
        
        # Pattern 4: "properti bebas banjir termahal/termurah"
        self._register_pattern(
            pattern=r'(properti|rumah|apartemen)\s+(bebas|tidak|aman|anti)\s+banjir\s+(termahal|termurah)',
            handler=self._handle_flood_with_price_superlative,
            priority=1
        )
        
        # Pattern 5: "cari yang ..." pattern
        self._register_pattern(
            pattern=r'(cari|mau|ingin|butuh)\s+(yang\s+)?(.+)',
            handler=self._handle_search_intent,
            priority=2
        )
        
        # Pattern 6: "yang paling ..." atau "paling ..."
        self._register_pattern(
            pattern=r'(yang\s+)?paling\s+(\w+)',
            handler=self._handle_superlative,
            priority=2
        )
        
        # Pattern 7: "tidak ..." atau "anti ..." (negation)
        self._register_pattern(
            pattern=r'(tidak|tdk|anti|jangan)\s+(\w+)',
            handler=self._handle_negation,
            priority=2
        )
        
        # Pattern 8: Simple property type + attribute
        self._register_pattern(
            pattern=r'(rumah|apartemen|apt|property)\s+(\w+)',
            handler=self._handle_simple_property_attribute,
            priority=3
        )
    
    def _register_pattern(self, pattern: str, handler: Callable, priority: int = 1):
        """Registrasi pattern baru"""
        compiled_pattern = re.compile(pattern, re.IGNORECASE)
        self.pattern_handlers.append({
            'pattern': compiled_pattern,
            'handler': handler,
            'priority': priority
        })
        # Sort by priority (higher priority first)
        self.pattern_handlers.sort(key=lambda x: x['priority'], reverse=True)
    
    def normalize_query(self, query: str) -> Dict:
        """Normalisasi query"""
        if not query or not isinstance(query, str):
            return {'original': '', 'normalized': '', 'tokens': [], 'word_count': 0}
        
        try:
            query = query.lower()
            query = re.sub(r'[^\w\s]', ' ', query)
            query = re.sub(r'\s+', ' ', query).strip()
            
            if not query:
                return {'original': query, 'normalized': '', 'tokens': [], 'word_count': 0}
            
            abbreviation_map = {'jln': 'jalan', 'jl': 'jalan', 'dkt': 'dekat', 
                              'mks': 'makassar', 'apt': 'apartemen', 'rmh': 'rumah'}
            
            words = query.split()
            normalized_words = []
            for word in words:
                normalized_words.append(abbreviation_map.get(word, word))
            
            return {
                'original': query,
                'normalized': ' '.join(normalized_words),
                'tokens': normalized_words,
                'word_count': len(normalized_words)
            }
        except Exception as e:
            print(f"Error normalizing query: {e}")
            return {'original': query, 'normalized': query, 'tokens': query.split(), 'word_count': len(query.split())}
    
    def parse_natural_language(self, query: str) -> Dict:
        """Parse query menggunakan pattern matching - TIDAK ADA HARD-CODED LAGI!"""
        try:
            normalized = self.normalize_query(query)
            
            # Coba semua pattern handler (dari priority tertinggi)
            for pattern_handler in self.pattern_handlers:
                match = pattern_handler['pattern'].search(normalized['normalized'])
                if match:
                    result = pattern_handler['handler'](query, normalized, match)
                    if result and result.get('confidence', 0) > 0.3:
                        return result
            
            # Jika tidak ada pattern yang match, gunakan general parser
            return self._parse_general_query(query, normalized)
            
        except Exception as e:
            print(f"Error parsing query: {e}")
            return self._create_empty_parsed_result(query)
    
    # ============================================
    # PATTERN HANDLERS - SETIAP QUERY TYPE MEMILIKI HANDLER SENDIRI
    # ============================================
    
    def _handle_apartment_not_noisy(self, query: str, normalized: Dict, match) -> Dict:
        """Handle: apartemen tidak berisik"""
        keywords = self._extract_keywords(normalized)
        
        # SPECIAL: Untuk kasus ini, kita cari apartemen dengan suara=tenang TAPI
        # jika tidak ada, kita tampilkan semua apartemen
        return {
            'original_query': query,
            'normalized_query': normalized['normalized'],
            'filters': {
                'text_search': normalized['normalized'],
                'attributes': {},  # Tidak paksa filter
                'price': None,
                'location': None,
                'must_have': [],   
                'must_not_have': [],
                'property_type': 'apartemen',
                'preferred_attribute': ('suara', 'tenang'),  # Preferred tapi tidak required
                'search_mode': 'partial'
            },
            'extracted_data': {
                'attributes': [],
                'keywords': keywords
            },
            'confidence': 0.9,
            'pattern_name': 'apartment_not_noisy'
        }
    
    def _handle_good_environment(self, query: str, normalized: Dict, match) -> Dict:
        """Handle: lingkungan bagus, lingkungannya bagus, kondisi bagus"""
        keywords = self._extract_keywords(normalized)
        
        return {
            'original_query': query,
            'normalized_query': normalized['normalized'],
            'filters': {
                'text_search': normalized['normalized'],
                'attributes': {'lingkungan': 'bersih'},
                'price': None,
                'location': None,
                'must_have': [],
                'must_not_have': []
            },
            'extracted_data': {
                'attributes': [{
                    'attribute': 'lingkungan',
                    'display_name': 'Kondisi Lingkungan',
                    'value': 'bersih',
                    'confidence': 1.0,
                    'source': 'semantic'
                }],
                'keywords': keywords
            },
            'confidence': 0.95,
            'pattern_name': 'good_environment'
        }
    
    def _handle_multiple_attributes(self, query: str, normalized: Dict, match) -> Dict:
        """Handle: rumah yang aman dan bersih"""
        keywords = self._extract_keywords(normalized)
        groups = match.groups()
        
        # groups[0]: property type (rumah/apartemen/properti)
        # groups[2]: attribute pertama (aman)
        # groups[3]: attribute kedua (bersih)
        
        property_type = groups[0] if groups[0] else None
        attr1 = groups[2] if len(groups) > 2 else None
        attr2 = groups[3] if len(groups) > 3 else None
        
        # Map words to attributes
        attribute_map = {
            'aman': ('keamanan', 'aman'),
            'bersih': ('lingkungan', 'bersih'),
            'tenang': ('suara', 'tenang'),
            'bebas': ('banjir', 'bebas'),
            'tidak banjir': ('banjir', 'bebas'),
            'murah': ('price_range', 'low'),
            'mahal': ('price_range', 'high')
        }
        
        filters_attrs = {}
        extracted_attrs = []
        
        for attr_word in [attr1, attr2]:
            if attr_word and attr_word in attribute_map:
                attr_name, attr_value = attribute_map[attr_word]
                filters_attrs[attr_name] = attr_value
                extracted_attrs.append({
                    'attribute': attr_name,
                    'display_name': self.attribute_types.get(attr_name, AttributeType()).display_name,
                    'value': attr_value,
                    'confidence': 0.9,
                    'source': 'semantic'
                })
        
        return {
            'original_query': query,
            'normalized_query': normalized['normalized'],
            'filters': {
                'text_search': normalized['normalized'],
                'attributes': filters_attrs,
                'price': None,
                'location': None,
                'must_have': [],
                'must_not_have': [],
                'property_type': property_type
            },
            'extracted_data': {
                'attributes': extracted_attrs,
                'keywords': keywords
            },
            'confidence': 0.9 if extracted_attrs else 0.5,
            'pattern_name': 'multiple_attributes'
        }
    
    def _handle_flood_with_price_superlative(self, query: str, normalized: Dict, match) -> Dict:
        """Handle: properti bebas banjir termahal/termurah"""
        keywords = self._extract_keywords(normalized)
        groups = match.groups()
        
        # groups[1]: bebas/tidak/aman
        # groups[2]: termahal/termurah
        price_order = 'desc' if groups[2] == 'termahal' else 'asc'
        
        return {
            'original_query': query,
            'normalized_query': normalized['normalized'],
            'filters': {
                'text_search': normalized['normalized'],
                'attributes': {'banjir': 'bebas'},
                'price': None,
                'location': None,
                'must_have': [],
                'must_not_have': [],
                'sort_by': 'price',
                'sort_order': price_order
            },
            'extracted_data': {
                'attributes': [{
                    'attribute': 'banjir',
                    'display_name': 'Rawan Banjir',
                    'value': 'bebas',
                    'confidence': 1.0,
                    'source': 'semantic'
                }],
                'keywords': keywords
            },
            'confidence': 0.96,
            'pattern_name': 'flood_with_price_superlative'
        }
    
    def _handle_search_intent(self, query: str, normalized: Dict, match) -> Dict:
        """Handle: cari yang ..., mau ..., ingin ..."""
        keywords = self._extract_keywords(normalized)
        search_terms = match.group(3) if match.group(3) else ""
        
        # Coba parse search terms dengan semantic mapping
        attributes = []
        filters_attrs = {}
        
        for keyword, (attr_name, attr_value) in self.semantic_mappings.items():
            if keyword in search_terms:
                if attr_name in self.attribute_types:
                    filters_attrs[attr_name] = attr_value
                    attributes.append({
                        'attribute': attr_name,
                        'display_name': self.attribute_types[attr_name].display_name,
                        'value': attr_value,
                        'confidence': 0.8,
                        'source': 'semantic'
                    })
        
        return {
            'original_query': query,
            'normalized_query': normalized['normalized'],
            'filters': {
                'text_search': normalized['normalized'],
                'attributes': filters_attrs,
                'price': None,
                'location': None,
                'must_have': [],
                'must_not_have': []
            },
            'extracted_data': {
                'attributes': attributes,
                'keywords': keywords
            },
            'confidence': 0.7 if attributes else 0.5,
            'pattern_name': 'search_intent'
        }
    
    def _handle_superlative(self, query: str, normalized: Dict, match) -> Dict:
        """Handle: yang paling ..., paling ..."""
        keywords = self._extract_keywords(normalized)
        superlative_word = match.group(2) if match.group(2) else ""
        
        # Map superlative words to attributes
        superlative_map = {
            'mahal': ('price', 'desc'),
            'murah': ('price', 'asc'),
            'aman': ('keamanan', 'aman'),
            'bersih': ('lingkungan', 'bersih'),
            'tenang': ('suara', 'tenang'),
            'bagus': ('lingkungan', 'bersih'),
            'baik': ('lingkungan', 'bersih')
        }
        
        if superlative_word in superlative_map:
            attr_name, attr_value = superlative_map[superlative_word]
            
            if attr_name == 'price':
                return {
                    'original_query': query,
                    'normalized_query': normalized['normalized'],
                    'filters': {
                        'text_search': normalized['normalized'],
                        'attributes': {},
                        'price': None,
                        'location': None,
                        'must_have': [],
                        'must_not_have': [],
                        'sort_by': 'price',
                        'sort_order': attr_value
                    },
                    'extracted_data': {
                        'attributes': [],
                        'keywords': keywords
                    },
                    'confidence': 0.8,
                    'pattern_name': 'superlative'
                }
            else:
                return {
                    'original_query': query,
                    'normalized_query': normalized['normalized'],
                    'filters': {
                        'text_search': normalized['normalized'],
                        'attributes': {attr_name: attr_value},
                        'price': None,
                        'location': None,
                        'must_have': [],
                        'must_not_have': []
                    },
                    'extracted_data': {
                        'attributes': [{
                            'attribute': attr_name,
                            'display_name': self.attribute_types.get(attr_name, AttributeType()).display_name,
                            'value': attr_value,
                            'confidence': 0.8,
                            'source': 'semantic'
                        }],
                        'keywords': keywords
                    },
                    'confidence': 0.8,
                    'pattern_name': 'superlative'
                }
        
        # Fallback
        return self._parse_general_query(query, normalized)
    
    def _handle_negation(self, query: str, normalized: Dict, match) -> Dict:
        """Handle: tidak ..., anti ..., jangan ..."""
        keywords = self._extract_keywords(normalized)
        negation_word = match.group(1)
        target_word = match.group(2)
        
        # Map negation words
        negation_map = {
            'berisik': ('suara', 'tenang'),
            'bising': ('suara', 'tenang'),
            'ramai': ('suara', 'tenang'),
            'banjir': ('banjir', 'bebas'),
            'rawan': ('banjir', 'bebas'),
            'kotor': ('lingkungan', 'bersih'),
            'tidak aman': ('keamanan', 'aman')
        }
        
        if target_word in negation_map:
            attr_name, attr_value = negation_map[target_word]
            
            return {
                'original_query': query,
                'normalized_query': normalized['normalized'],
                'filters': {
                    'text_search': normalized['normalized'],
                    'attributes': {attr_name: attr_value},
                    'price': None,
                    'location': None,
                    'must_have': [],
                    'must_not_have': []
                },
                'extracted_data': {
                    'attributes': [{
                        'attribute': attr_name,
                        'display_name': self.attribute_types.get(attr_name, AttributeType()).display_name,
                        'value': attr_value,
                        'confidence': 0.85,
                        'source': 'negation'
                    }],
                    'keywords': keywords
                },
                'confidence': 0.85,
                'pattern_name': 'negation'
            }
        
        return self._parse_general_query(query, normalized)
    
    def _handle_simple_property_attribute(self, query: str, normalized: Dict, match) -> Dict:
        """Handle: rumah tenang, apartemen bersih"""
        keywords = self._extract_keywords(normalized)
        property_type = match.group(1)
        attribute_word = match.group(2)
        
        # Map simple attributes
        simple_map = {
            'tenang': ('suara', 'tenang'),
            'bersih': ('lingkungan', 'bersih'),
            'aman': ('keamanan', 'aman'),
            'bebas': ('banjir', 'bebas'),
            'murah': ('price_range', 'low'),
            'mahal': ('price_range', 'high')
        }
        
        if attribute_word in simple_map:
            attr_name, attr_value = simple_map[attribute_word]
            
            return {
                'original_query': query,
                'normalized_query': normalized['normalized'],
                'filters': {
                    'text_search': normalized['normalized'],
                    'attributes': {attr_name: attr_value},
                    'price': None,
                    'location': None,
                    'must_have': [],
                    'must_not_have': [],
                    'property_type': property_type
                },
                'extracted_data': {
                    'attributes': [{
                        'attribute': attr_name,
                        'display_name': self.attribute_types.get(attr_name, AttributeType()).display_name,
                        'value': attr_value,
                        'confidence': 0.8,
                        'source': 'simple'
                    }],
                    'keywords': keywords
                },
                'confidence': 0.8,
                'pattern_name': 'simple_property_attribute'
            }
        
        return self._parse_general_query(query, normalized)
    
    # ============================================
    # HELPER METHODS (SAME AS BEFORE)
    # ============================================
    
    def _parse_general_query(self, query: str, normalized: Dict) -> Dict:
        """Parse untuk query umum"""
        keywords = self._extract_keywords(normalized)
        
        attributes = []
        for keyword, (attr_name, attr_value) in self.semantic_mappings.items():
            if keyword in normalized['normalized']:
                attributes.append({
                    'attribute': attr_name,
                    'display_name': self.attribute_types.get(attr_name, AttributeType()).display_name,
                    'value': attr_value,
                    'confidence': 0.9,
                    'source': 'semantic'
                })
        
        filters = {
            'text_search': normalized['normalized'],
            'attributes': {},
            'price': None,
            'location': None,
            'must_have': [],
            'must_not_have': []
        }
        
        for attr in attributes:
            filters['attributes'][attr['attribute']] = attr['value']
        
        if keywords['locations']:
            filters['location'] = keywords['locations'][0]
        
        # Check for price superlatives
        if 'termahal' in query.lower():
            filters['sort_by'] = 'price'
            filters['sort_order'] = 'desc'
        elif 'termurah' in query.lower():
            filters['sort_by'] = 'price'
            filters['sort_order'] = 'asc'
        
        return {
            'original_query': query,
            'normalized_query': normalized['normalized'],
            'filters': filters,
            'extracted_data': {
                'attributes': attributes,
                'keywords': keywords
            },
            'confidence': 0.8 if attributes else 0.5,
            'pattern_name': 'general'
        }
    
    def _create_empty_parsed_result(self, query: str) -> Dict:
        """Buat hasil parsing kosong"""
        return {
            'original_query': query,
            'normalized_query': '',
            'filters': {
                'text_search': '',
                'attributes': {},
                'price': None,
                'location': None,
                'must_have': [],
                'must_not_have': []
            },
            'extracted_data': {
                'attributes': [],
                'keywords': {'keywords': []}
            },
            'confidence': 0.0,
            'pattern_name': 'none'
        }
    
    def _extract_keywords(self, query_data: Dict) -> Dict:
        """Extract keywords sederhana"""
        result = {
            'locations': [],
            'price_range': None,
            'keywords': query_data['tokens'],
            'negations': [],
            'property_types': [],
        }
        
        try:
            tokens = query_data['tokens']
            makassar_areas = ['makassar', 'panakkukang', 'btp', 'mariso', 'rappocini', 'tamalate']
            
            for token in tokens:
                for area in makassar_areas:
                    if area in token:
                        result['locations'].append(area)
                
                if token in ['rumah', 'apartemen', 'townhouse', 'villa']:
                    result['property_types'].append(token)
                
                if token in self.negations:
                    result['negations'].append(token)
                    
        except:
            pass
        
        return result
    
    # ============================================
    # SEARCH METHOD (SAME LOGIC, BUT WITH PATTERN AWARENESS)
    # ============================================
    
    def search(self, query: str, limit: int = 50) -> Dict:
        """Search dengan pattern-aware matching"""
        start_time = datetime.now()
        
        try:
            if not query or not query.strip():
                return self._get_random_recommendations(query, start_time)
            
            parsed = self.parse_natural_language(query)
            
            # TAMPILKAN PATTERN NAME DI DEBUG (opsional)
            if 'pattern_name' in parsed:
                print(f"Query '{query}' matched pattern: {parsed['pattern_name']}")
            
            all_properties = Property.query.all()
            
            if not all_properties:
                return self._create_empty_search_result(query, parsed, start_time, "Tidak ada properti dalam database")
            
            # Exact matches
            exact_matches = []
            for prop in all_properties:
                if self._is_exact_match(prop, parsed['filters']):
                    exact_matches.append(prop)
            
            # Partial matches
            partial_matches = []
            if not exact_matches or parsed.get('pattern_name') == 'apartment_not_noisy':
                for prop in all_properties:
                    if prop not in exact_matches:
                        if self._is_partial_match(prop, parsed['filters'], query, parsed.get('pattern_name')):
                            partial_matches.append(prop)
            
            all_matches = exact_matches + partial_matches
            
            if not all_matches:
                all_matches = self._get_random_sample(all_properties, 5)
                message = "Tidak ditemukan properti yang sesuai. Berikut rekomendasi acak:"
            else:
                if exact_matches:
                    message = f"Ditemukan {len(exact_matches)} properti yang tepat sesuai kriteria"
                    if partial_matches:
                        message += f" dan {len(partial_matches)} properti dengan kriteria sebagian"
                else:
                    message = f"Ditemukan {len(partial_matches)} properti dengan kriteria sebagian"
            
            # Apply sorting
            if parsed['filters'].get('sort_by') == 'price':
                reverse = parsed['filters'].get('sort_order') == 'desc'
                all_matches.sort(key=lambda x: x.price or 0, reverse=reverse)
            
            # Calculate scores
            scored_results = []
            for prop in all_matches[:limit]:
                score, match_type = self._calculate_match_score(prop, parsed, query)
                scored_results.append({
                    'property': prop,
                    'score': score,
                    'match_type': match_type,
                    'match_reasons': self._get_match_reasons(prop, parsed, query)
                })
            
            if parsed['filters'].get('sort_by') != 'price':
                scored_results.sort(key=lambda x: x['score'], reverse=True)
            
            self._log_search(query, len(scored_results))
            
            return {
                'query': query,
                'parsed_query': parsed,
                'results': [r['property'] for r in scored_results],
                'scored_results': scored_results,
                'total_results': len(scored_results),
                'search_time_ms': (datetime.now() - start_time).total_seconds() * 1000,
                'success': True,
                'message': message
            }
            
        except Exception as e:
            print(f"Search error: {e}")
            return self._create_error_result(query, e, start_time)
    
    def _is_exact_match(self, property, filters: Dict) -> bool:
        """Cek apakah properti exact match dengan semua kriteria"""
        try:
            property_attrs = {a.attribute_type.name: a.value for a in property.attributes}
            
            for attr_name, expected_value in filters.get('attributes', {}).items():
                if attr_name not in property_attrs:
                    return False
                if property_attrs[attr_name] != expected_value:
                    return False
            
            for attr_name in filters.get('must_have', []):
                if attr_name not in property_attrs:
                    return False
            
            for item in filters.get('must_not_have', []):
                attr_name = item['attribute']
                attr_value = item['value']
                
                if attr_name in property_attrs:
                    if attr_value is None or property_attrs[attr_name] == attr_value:
                        return False
            
            if filters.get('property_type'):
                prop_type = filters['property_type'].lower()
                if prop_type not in property.name.lower():
                    return False
            
            if filters.get('location'):
                loc = filters['location'].lower()
                if loc not in property.location.lower():
                    return False
            
            return True
            
        except:
            return False
    
    def _is_partial_match(self, property, filters: Dict, query: str, pattern_name: str = None) -> bool:
        """Cek apakah properti partial match"""
        try:
            query_lower = query.lower()
            property_attrs = {a.attribute_type.name: a.value for a in property.attributes}
            
            # SPECIAL PATTERN: "apartemen tidak berisik"
            if pattern_name == 'apartment_not_noisy':
                return 'apartemen' in property.name.lower()
            
            # Check property type
            if filters.get('property_type'):
                prop_type = filters['property_type'].lower()
                if prop_type in property.name.lower():
                    return True
            
            # Check at least one attribute match
            matched_attrs = 0
            total_attrs = len(filters.get('attributes', {}))
            
            for attr_name, expected_value in filters.get('attributes', {}).items():
                if attr_name in property_attrs:
                    if property_attrs[attr_name] == expected_value:
                        matched_attrs += 1
            
            if total_attrs > 0 and matched_attrs > 0:
                return True
            
            # Check location
            if filters.get('location'):
                loc = filters['location'].lower()
                if loc in property.location.lower():
                    return True
            
            # Check text match
            search_text = f"{property.name} {property.description}".lower()
            if filters.get('text_search'):
                for word in filters['text_search'].split():
                    if len(word) > 3 and word in search_text:
                        return True
            
            return False
            
        except:
            return False
    
    def _calculate_match_score(self, property, parsed: Dict, query: str) -> Tuple[int, str]:
        """Hitung score match"""
        try:
            query_lower = query.lower()
            filters = parsed['filters']
            property_attrs = {a.attribute_type.name: a.value for a in property.attributes}
            
            score = 0
            
            # Exact attributes match
            exact_attrs = 0
            for attr_name, expected_value in filters.get('attributes', {}).items():
                if attr_name in property_attrs and property_attrs[attr_name] == expected_value:
                    exact_attrs += 1
                    score += 30
            
            # Property type match
            if filters.get('property_type'):
                prop_type = filters['property_type'].lower()
                if prop_type in property.name.lower():
                    score += 20
            
            # Location match
            if filters.get('location'):
                loc = filters['location'].lower()
                if loc in property.location.lower():
                    score += 15
            
            # Text match
            search_text = f"{property.name} {property.location} {property.description}".lower()
            if filters.get('text_search'):
                for word in filters['text_search'].split():
                    if len(word) > 3 and word in search_text:
                        score += 5
            
            # Special pattern bonus
            pattern_name = parsed.get('pattern_name')
            if pattern_name == 'apartment_not_noisy':
                if 'apartemen' in property.name.lower():
                    score += 25
                    if 'suara' in property_attrs and property_attrs['suara'] == 'tenang':
                        score += 50
            
            # Determine match type
            total_filters = len(filters.get('attributes', {}))
            if filters.get('property_type'):
                total_filters += 1
            if filters.get('location'):
                total_filters += 1
            
            if total_filters > 0:
                match_ratio = exact_attrs / total_filters if total_filters > 0 else 0
                if match_ratio >= 0.8:
                    match_type = 'exact'
                elif match_ratio >= 0.3:
                    match_type = 'partial'
                else:
                    match_type = 'recommended'
            else:
                match_type = 'recommended'
            
            return min(score, 100), match_type
            
        except:
            return 0, 'recommended'
    
    def _get_match_reasons(self, property, parsed: Dict, query: str) -> List[str]:
        """Dapatkan alasan match"""
        reasons = []
        
        try:
            property_attrs = {a.attribute_type.name: a.value for a in property.attributes}
            filters = parsed['filters']
            
            if filters.get('property_type'):
                prop_type = filters['property_type'].lower()
                if prop_type in property.name.lower():
                    reasons.append(f"Tipe: {prop_type}")
            
            for attr_name, expected_value in filters.get('attributes', {}).items():
                if attr_name in property_attrs:
                    if property_attrs[attr_name] == expected_value:
                        reasons.append(f"{attr_name}: {expected_value}")
                    elif parsed.get('pattern_name') == 'apartment_not_noisy' and attr_name == 'suara':
                        reasons.append(f"{attr_name}: {property_attrs[attr_name]}")
            
            if filters.get('location'):
                loc = filters['location'].lower()
                if loc in property.location.lower():
                    reasons.append(f"Lokasi: {loc}")
            
            if not reasons:
                if 'apartemen' in query.lower() and 'apartemen' in property.name.lower():
                    reasons.append("Apartemen tersedia")
                else:
                    reasons.append("Properti tersedia")
            
        except:
            reasons = ["Properti tersedia"]
        
        return reasons[:3]
    
    def _get_random_sample(self, properties: List, count: int = 5) -> List:
        """Dapatkan sampel acak"""
        try:
            if len(properties) <= count:
                return list(properties)
            return random.sample(properties, count)
        except:
            return properties[:count]
    
    def _get_random_recommendations(self, query: str, start_time) -> Dict:
        """Beri rekomendasi acak"""
        all_properties = Property.query.all()
        random_properties = self._get_random_sample(all_properties, 5)
        
        scored_results = []
        for prop in random_properties:
            scored_results.append({
                'property': prop,
                'score': 0,
                'match_type': 'recommended',
                'match_reasons': ['Rekomendasi acak']
            })
        
        return {
            'query': query,
            'parsed_query': self._create_empty_parsed_result(query),
            'results': random_properties,
            'scored_results': scored_results,
            'total_results': len(random_properties),
            'search_time_ms': (datetime.now() - start_time).total_seconds() * 1000,
            'success': True,
            'message': 'Rekomendasi properti acak'
        }
    
    def _create_empty_search_result(self, query: str, parsed: Dict, start_time, message: str) -> Dict:
        """Buat hasil search kosong"""
        return {
            'query': query,
            'parsed_query': parsed,
            'results': [],
            'scored_results': [],
            'total_results': 0,
            'search_time_ms': (datetime.now() - start_time).total_seconds() * 1000,
            'success': True,
            'message': message
        }
    
    def _create_error_result(self, query: str, error: Exception, start_time) -> Dict:
        """Buat hasil error"""
        return {
            'query': query,
            'error': str(error),
            'results': [],
            'total_results': 0,
            'search_time_ms': (datetime.now() - start_time).total_seconds() * 1000,
            'success': False
        }
    
    def _log_search(self, query: str, result_count: int):
        """Log pencarian"""
        try:
            search_log = SearchHistory(
                query=query[:500],
                result_count=result_count
            )
            db.session.add(search_log)
            db.session.commit()
            
            self.search_history.append(query)
            if len(self.search_history) > 50:
                self.search_history = self.search_history[-50:]
        except:
            pass
    
    def get_search_suggestions(self, partial_query: str) -> List[str]:
        """Beri saran pencarian"""
        suggestions = []
        
        try:
            if not partial_query or len(partial_query) < 2:
                return []
            
            partial_lower = partial_query.lower()
            
            # Saran berdasarkan pattern
            pattern_suggestions = [
                "rumah tidak banjir",
                "apartemen tidak berisik",
                "rumah aman dan bersih",
                "properti bebas banjir termahal",
                "cari yang lingkungannya bagus",
                "rumah tenang di makassar",
                "apartemen murah di btp",
                "properti untuk keluarga"
            ]
            
            for suggestion in pattern_suggestions:
                if partial_lower in suggestion.lower():
                    suggestions.append(suggestion)
            
            # Saran berdasarkan atribut
            for attr_name, attr_type in self.attribute_types.items():
                if partial_lower in attr_type.display_name.lower():
                    suggestions.append(f"{attr_type.display_name} ...")
            
            # Saran lokasi
            locations = ['Makassar', 'Panakkukang', 'BTP', 'Mariso', 'Tamalate', 'Rappocini']
            for loc in locations:
                if partial_lower in loc.lower():
                    suggestions.append(f"di {loc}")
            
            return list(dict.fromkeys(suggestions))[:8]
            
        except:
            return []
    
    # ============================================
    # UTILITY METHOD: TAMBAH PATTERN BARU
    # ============================================
    
    def add_pattern(self, pattern: str, handler_function: Callable, priority: int = 1):
        """Tambah pattern baru secara dinamis - INI YANG MEMBUAT SCALABLE!"""
        self._register_pattern(pattern, handler_function, priority)
        print(f"Pattern added: {pattern} with priority {priority}")