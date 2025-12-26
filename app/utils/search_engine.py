# app/utils/search_engine.py - ENHANCED VERSION
import re
import json
from datetime import datetime
from rapidfuzz import fuzz, process
import Levenshtein
from typing import Dict, List, Tuple, Optional, Any
from app.models import db, Property, AttributeType, PropertyAttribute, SearchHistory

class SmartSearchEngine:
    def __init__(self):
        self.threshold = 85  # Similarity threshold (0-100)
        self.synonyms_cache = {}
        self.attribute_cache = {}
        self.semantic_mappings = {}
        self.search_history = []
        self._load_data()
    
    def _load_data(self):
        """Load semua data yang diperlukan untuk pencarian"""
        # Load attribute types
        self.attribute_types = {at.name: at for at in AttributeType.query.all()}
        
        # Load sinonim bawaan
        self._load_default_synonyms()
        
        # Load semantic mappings untuk atribut yang ada
        self._load_semantic_mappings()
        
        # Cache untuk performa
        self._build_search_index()
        
        # Load recent search history untuk pembelajaran
        self._load_search_history()
    
    def _load_default_synonyms(self):
        """Sinonim default untuk bahasa Indonesia property"""
        self.default_synonyms = {
            # Banjir
            'banjir': ['air', 'genangan', 'kebanjiran', 'terendam', 'rawan'],
            'tidak banjir': ['bebas banjir', 'aman banjir', 'tidak pernah banjir', 'kering'],
            'rawan banjir': ['sering banjir', 'langganan banjir', 'daerah banjir'],
            
            # Suara
            'tenang': ['sepi', 'sunyi', 'adem', 'nyaman', 'tidak berisik'],
            'berisik': ['ramai', 'bising', 'hiruk pikuk', 'ribut'],
            
            # Lokasi
            'makassar': ['makasar', 'mks', 'kota makassar', 'daeng'],
            'panakkukang': ['panakukang', 'pnk'],
            'btp': ['batua', 'tanjung batu'],
            'dekat': ['dekatan', 'deket', 'deketan', 'sekitar', 'dkt'],
            'jauh': ['jauhan', 'jauh dari'],
            
            # Harga
            'murah': ['terjangkau', 'hemat', 'miring', 'bersahabat'],
            'mahal': ['tinggi', 'premium', 'eksklusif', 'mewah'],
            
            # Lingkungan
            'bersih': ['rapi', 'terawat', 'indah', 'asri', 'hijau'],
            'kotor': ['kumuh', 'jorok', 'berantakan', 'tidak terawat'],
            
            # Umum
            'rumah': ['house', 'home', 'hunian', 'tempat tinggal'],
            'apartemen': ['apart', 'apt', 'flat', 'unit'],
            'properti': ['property', 'real estate', 'rumah', 'tanah'],
            'cari': ['carikan', 'temukan', 'lihat', 'tampilkan'],
        }
        
        # Negations
        self.negations = ['tidak', 'bukan', 'jangan', 'tanpa', 'non', 'anti', 'hindari']
        
        # Comparators
        self.comparators = {
            'kurang': '<',
            'lebih': '>',
            'dibawah': '<',
            'di bawah': '<',
            'diatas': '>',
            'di atas': '>',
            'sekitar': '≈',
            'max': '<=',
            'min': '>=',
            'paling': 'top',
            'termahal': 'top_price',
            'termurah': 'bottom_price'
        }
    
    def _load_semantic_mappings(self):
        """Load mapping kata sifat ke atribut spesifik"""
        self.semantic_mappings = {
            # Keamanan
            'aman': ('keamanan', 'aman'),
            'aman sekali': ('keamanan', 'aman'),
            'sangat aman': ('keamanan', 'aman'),
            'keamanan tinggi': ('keamanan', 'aman'),
            'keamanan bagus': ('keamanan', 'aman'),
            'aman dan nyaman': ('keamanan', 'aman'),
            'aman untuk keluarga': ('keamanan', 'aman'),
            
            # Lingkungan
            'bersih': ('lingkungan', 'bersih'),
            'bersih sekali': ('lingkungan', 'bersih'),
            'sangat bersih': ('lingkungan', 'bersih'),
            'lingkungan bagus': ('lingkungan', 'bersih'),
            'lingkungan baik': ('lingkungan', 'bersih'),
            'lingkungan indah': ('lingkungan', 'bersih'),
            'lingkungan asri': ('lingkungan', 'bersih'),
            'lingkungan nyaman': ('lingkungan', 'bersih'),
            'lingkungan rapi': ('lingkungan', 'bersih'),
            'lingkungan terawat': ('lingkungan', 'bersih'),
            'bersih dan rapi': ('lingkungan', 'bersih'),
            
            # Suara
            'tenang': ('suara', 'tenang'),
            'sunyi': ('suara', 'tenang'),
            'sepi': ('suara', 'tenang'),
            'tidak berisik': ('suara', 'tenang'),
            'anti bising': ('suara', 'tenang'),
            'suara pelan': ('suara', 'tenang'),
            'tenang dan damai': ('suara', 'tenang'),
            'lingkungan tenang': ('suara', 'tenang'),
            'tidak bising': ('suara', 'tenang'),
            'tidak ramai': ('suara', 'tenang'),
            
            'berisik': ('suara', 'berisik'),
            'ramai': ('suara', 'berisik'),
            'bising': ('suara', 'berisik'),
            'suara keras': ('suara', 'berisik'),
            'hiruk pikuk': ('suara', 'berisik'),
            'ramai dan bising': ('suara', 'berisik'),
            
            # Banjir
            'bebas banjir': ('banjir', 'bebas'),
            'tidak banjir': ('banjir', 'bebas'),
            'aman banjir': ('banjir', 'bebas'),
            'anti banjir': ('banjir', 'bebas'),
            'kering': ('banjir', 'bebas'),
            'tidak pernah banjir': ('banjir', 'bebas'),
            'bebas dari banjir': ('banjir', 'bebas'),
            'aman dari banjir': ('banjir', 'bebas'),
            'tidak terkena banjir': ('banjir', 'bebas'),
            
            'rawan banjir': ('banjir', 'rawan'),
            'sering banjir': ('banjir', 'rawan'),
            'langganan banjir': ('banjir', 'rawan'),
            'daerah banjir': ('banjir', 'rawan'),
            'rentan banjir': ('banjir', 'rawan'),
            'mudah banjir': ('banjir', 'rawan'),
            
            # FIX untuk "bagus" dan variasi
            'bagus': ('lingkungan', 'bersih'),
            'bagus sekali': ('lingkungan', 'bersih'),
            'sangat bagus': ('lingkungan', 'bersih'),
            'lingkungan bagus': ('lingkungan', 'bersih'),
            'lingkungannya bagus': ('lingkungan', 'bersih'),
            'yg bagus': ('lingkungan', 'bersih'),
            'yang bagus': ('lingkungan', 'bersih'),
            
            # FIX untuk "tidak berisik" yang lebih kuat
            'tidak berisik': ('suara', 'tenang'),
            'tdk berisik': ('suara', 'tenang'),
            'bukan berisik': ('suara', 'tenang'),
            'anti berisik': ('suara', 'tenang'),
            'tidak bising': ('suara', 'tenang'),
            'tdk bising': ('suara', 'tenang'),
            'tidak ramai': ('suara', 'tenang'),
            
            # Kata dengan akhiran "-nya"
            'lingkungannya': ('lingkungan', 'bersih'),
            'keamanannya': ('keamanan', 'aman'),
            'kebisingannya': ('suara', 'tenang'),
            
            'tidak berisik': ('suara', 'tenang'),
            'apartemen tidak berisik': ('suara', 'tenang'),
            'lingkungannya bagus': ('lingkungan', 'bersih'),
            'bagus': ('lingkungan', 'bersih'),
            
            
            # Nilai tengah (jika ada kata "sedang")
            'sedang': ('*', 'sedang'),  # Wildcard untuk atribut apa pun
        }
        
        # Superlatives mapping
        self.superlatives = {
            'termahal': ('price', 'desc'),
            'paling mahal': ('price', 'desc'),
            'harga tertinggi': ('price', 'desc'),
            
            'termurah': ('price', 'asc'),
            'paling murah': ('price', 'asc'),
            'harga terendah': ('price', 'asc'),
            
            'terbaik': ('quality', 'desc'),
            'paling bagus': ('quality', 'desc'),
            
            'terbersih': ('lingkungan', 'bersih'),
            'paling bersih': ('lingkungan', 'bersih'),
            
            'teraman': ('keamanan', 'aman'),
            'paling aman': ('keamanan', 'aman'),
            
            'tertenang': ('suara', 'tenang'),
            'paling tenang': ('suara', 'tenang'),
        }
    
    def _build_search_index(self):
        """Membangun indeks pencarian untuk performa"""
        self.property_index = []
        properties = Property.query.all()
        
        for prop in properties:
            # Gabungkan semua teks yang bisa dicari
            search_text = f"{prop.name} {prop.location} {prop.description}"
            
            # Tambahkan atribut
            for attr in prop.attributes:
                search_text += f" {attr.attribute_type.display_name} {attr.value}"
            
            self.property_index.append({
                'id': prop.id,
                'text': search_text.lower(),
                'property': prop
            })
    
    def _load_search_history(self):
        """Load recent search history untuk pembelajaran"""
        try:
            recent_searches = SearchHistory.query.order_by(
                SearchHistory.searched_at.desc()
            ).limit(50).all()
            self.search_history = [sh.query for sh in recent_searches]
        except:
            self.search_history = []
    
    def normalize_query(self, query: str) -> Dict:
        """Normalisasi query: lowercase, hapus tanda baca, expand singkatan"""
        # Lowercase
        query = query.lower()
        
        # Hapus tanda baca
        query = re.sub(r'[^\w\s]', ' ', query)
        
        # Normalisasi whitespace
        query = re.sub(r'\s+', ' ', query).strip()
        
        # Expand singkatan umum
        abbreviation_map = {
            'jln': 'jalan',
            'jl': 'jalan',
            'dkt': 'dekat',
            'deket': 'dekat',
            'mks': 'makassar',
            'apt': 'apartemen',
            'rmh': 'rumah',
            'rsh': 'rumah',
            'apt': 'apartemen',
            'appt': 'apartemen',
            'pro': 'properti',
            'prop': 'properti',
            'bln': 'bulan',
            'thn': 'tahun',
            'jth': 'jatuh',
        }
        
        words = query.split()
        normalized_words = []
        for word in words:
            # Cek singkatan
            if word in abbreviation_map:
                normalized_words.append(abbreviation_map[word])
            # Expand sinonim
            elif word in self.default_synonyms:
                # Gunakan kata pertama dari sinonim
                normalized_words.append(word)
            else:
                normalized_words.append(word)
        
        normalized_query = ' '.join(normalized_words)
        
        # Expand sinonim multi-word
        for phrase, synonyms in self.default_synonyms.items():
            if phrase in normalized_query:
                # Tambahkan sinonim sebagai alternatif
                for synonym in synonyms:
                    if synonym not in normalized_query:
                        normalized_query += f" {synonym}"
        
        return {
            'original': query,
            'normalized': normalized_query,
            'tokens': normalized_words,
            'word_count': len(normalized_words)
        }
    
    def find_similar_keywords(self, word: str, keyword_list: List[str]) -> Optional[Tuple[str, float]]:
        """Mencari kata yang mirip dengan typo tolerance"""
        if not keyword_list:
            return None
        
        # Coba exact match dulu
        if word in keyword_list:
            return (word, 100.0)
        
        # Gunakan Jaro-Winkler distance (bagus untuk typo)
        best_match = None
        best_score = 0
        
        for keyword in keyword_list:
            # Jaro-Winkler similarity
            similarity = Levenshtein.jaro_winkler(word, keyword) * 100
            
            # Jika sangat mirip (> 90%), langsung return
            if similarity > 90:
                return (keyword, similarity)
            
            if similarity > best_score and similarity > self.threshold:
                best_score = similarity
                best_match = keyword
        
        return (best_match, best_score) if best_match else None
    
    def extract_attributes_from_query(self, query_data: Dict) -> List[Dict]:
        """Extract atribut dari query yang dinormalisasi"""
        attributes = []
        tokens = query_data['tokens']
        query_text = query_data['normalized']
        
        # Step 1: Cari atribut yang disebutkan secara eksplisit
        for i, token in enumerate(tokens):
            # Cek jika token adalah nama atribut
            for attr_name, attr_type in self.attribute_types.items():
                # Cari kemiripan dengan nama atau display name
                match = self.find_similar_keywords(token, [attr_name, attr_type.display_name.lower()])
                if match:
                    keyword, score = match
                    
                    # Cari nilai atribut (kata berikutnya atau sebelumnya)
                    value = None
                    
                    # Cek kata setelahnya
                    if i + 1 < len(tokens):
                        next_token = tokens[i + 1]
                        if attr_type.options:
                            try:
                                options = json.loads(attr_type.options)
                                value_match = self.find_similar_keywords(next_token, options)
                                if value_match:
                                    value, _ = value_match
                            except:
                                pass
                    
                    # Cek kata sebelumnya (untuk pola "tidak [atribut]")
                    if i > 0 and tokens[i-1] in self.negations:
                        # Ini adalah atribut yang dinegasi
                        value = None  # Akan ditangani di step negasi
                    
                    attributes.append({
                        'attribute': attr_name,
                        'display_name': attr_type.display_name,
                        'value': value,
                        'confidence': score / 100,
                        'position': i,
                        'source': 'explicit',
                        'negated': i > 0 and tokens[i-1] in self.negations
                    })
        
        # Step 2: Cari atribut berdasarkan semantic mapping
        semantic_attributes = self.extract_semantic_attributes(query_data)
        attributes.extend(semantic_attributes)
        
        # Step 3: Remove duplicates (prioritaskan semantic over explicit)
        seen = set()
        unique_attributes = []
        for attr in attributes:
            key = (attr['attribute'], attr.get('value', ''), attr.get('negated', False))
            if key not in seen:
                seen.add(key)
                unique_attributes.append(attr)
        
        return unique_attributes
    
    def extract_semantic_attributes(self, query_data: Dict) -> List[Dict]:
        """Extract atribut berdasarkan pemahaman semantik"""
        attributes = []
        query_text = query_data['normalized']
        
        # Cari semua pola semantik dalam query
        for keyword, (attr_name, attr_value) in self.semantic_mappings.items():
            if keyword in query_text:
                # Handle wildcard untuk "sedang"
                if attr_name == '*' and attr_value == 'sedang':
                    # "sedang" bisa diterapkan ke semua atribut
                    for at_name in self.attribute_types:
                        attributes.append({
                            'attribute': at_name,
                            'display_name': self.attribute_types[at_name].display_name,
                            'value': 'sedang',
                            'confidence': 0.8,
                            'source': 'semantic',
                            'keyword': keyword,
                            'negated': False
                        })
                elif attr_name in self.attribute_types:
                    attributes.append({
                        'attribute': attr_name,
                        'display_name': self.attribute_types[attr_name].display_name,
                        'value': attr_value,
                        'confidence': 0.9,
                        'source': 'semantic',
                        'keyword': keyword,
                        'negated': False
                    })
        
        return attributes
    
    def extract_keywords(self, query_data: Dict) -> Dict:
        """Extract keywords dan intent dari query"""
        result = {
            'locations': [],
            'price_range': None,
            'keywords': [],
            'negations': [],
            'comparisons': [],
            'superlatives': [],
            'property_types': [],
            'intent': 'search'  # Default intent
        }
        
        tokens = query_data['tokens']
        query_text = query_data['normalized']
        
        # Cari intent
        intent_words = ['cari', 'carikan', 'temukan', 'lihat', 'tampilkan', 'ingin', 'mau', 'butuh']
        for word in intent_words:
            if word in query_text:
                result['intent'] = word
                break
        
        # Pattern matching untuk berbagai tipe
        for i, token in enumerate(tokens):
            # Lokasi (sederhana: cek jika mengandung nama wilayah Makassar)
            makassar_areas = ['makassar', 'panakkukang', 'btp', 'mariso', 'wajo', 'rappocini', 
                            'tamalate', 'manggala', 'tallo', 'ujung pandang', 'daya', 'parangloe']
            
            for area in makassar_areas:
                if token == area or area in token:
                    result['locations'].append(area)
            
            # Property type
            property_types = ['rumah', 'apartemen', 'townhouse', 'villa', 'ruko', 'kantor', 'tanah']
            if token in property_types:
                result['property_types'].append(token)
            
            # Harga pattern
            price_patterns = [
                (r'(\d+)\s*juta', lambda m: int(m.group(1)) * 1000000),
                (r'(\d+)\s*m', lambda m: int(m.group(1)) * 1000000),
                (r'rp\s*(\d+)', lambda m: int(m.group(1))),
                (r'(\d+)\s*ribu', lambda m: int(m.group(1)) * 1000),
                (r'(\d+\.?\d*)\s*milyar', lambda m: float(m.group(1)) * 1000000000),
                (r'(\d+)\s*M', lambda m: int(m.group(1)) * 1000000),
            ]
            
            for pattern, converter in price_patterns:
                match = re.search(pattern, token)
                if match:
                    price_value = converter(match)
                    
                    # Cek kata sebelum/sesudah untuk konteks
                    context = '='
                    if i > 0 and tokens[i-1] in ['kurang', 'dibawah', 'max', 'maksimal']:
                        context = '<='
                    elif i > 0 and tokens[i-1] in ['lebih', 'diatas', 'min', 'minimal']:
                        context = '>='
                    elif i > 0 and tokens[i-1] in ['sekitar', 'kira', 'kurang lebih']:
                        context = '≈'
                    
                    result['price_range'] = {
                        'value': price_value,
                        'operator': context,
                        'context': token
                    }
            
            # Negasi
            if token in self.negations:
                result['negations'].append({
                    'word': token,
                    'position': i,
                    'next_word': tokens[i + 1] if i + 1 < len(tokens) else None
                })
            
            # Perbandingan
            if token in self.comparators:
                result['comparisons'].append({
                    'word': token,
                    'operator': self.comparators[token],
                    'position': i
                })
            
            # Superlatives
            for superlative in self.superlatives:
                if superlative in token or token in superlative:
                    result['superlatives'].append({
                        'word': superlative,
                        'type': self.superlatives[superlative][0],
                        'order': self.superlatives[superlative][1] if len(self.superlatives[superlative]) > 1 else None
                    })
            
            # Keywords umum
            if len(token) > 2 and token not in self.negations:  # Abaikan kata terlalu pendek dan negasi
                result['keywords'].append(token)
        
        return result
    
    # CARI method parse_natural_language() dan GANTI DENGAN:

    def parse_natural_language(self, query: str) -> Dict:
        """Parse query dengan special cases tapi TANPA recursion"""
        # Step 1: Normalisasi
        normalized = self.normalize_query(query)
        query_lower = query.lower()
        
        # SPECIAL CASE 1: "apartemen tidak berisik"
        if 'apartemen' in query_lower and ('tidak berisik' in query_lower or 'tdk berisik' in query_lower):
            # Return special case langsung
            return {
                'original_query': query,
                'normalized_query': normalized['normalized'],
                'filters': {
                    'text_search': normalized['normalized'],
                    'attributes': {'suara': 'tenang'},
                    'price': None,
                    'location': None,
                    'must_have': ['suara'],
                    'must_not_have': [],
                    'sort_by': None,
                    'sort_order': 'desc',
                    'property_type': 'apartemen',
                    'superlatives': []
                },
                'extracted_data': {
                    'attributes': [{
                        'attribute': 'suara',
                        'display_name': 'Tingkat Kebisingan',
                        'value': 'tenang',
                        'confidence': 1.0,
                        'source': 'special_case',
                        'negated': False
                    }],
                    'keywords': self.extract_keywords(normalized)
                },
                'confidence': 0.95
            }
        
        # SPECIAL CASE 2: "lingkungannya bagus" atau variasi
        if any(word in query_lower for word in ['lingkungannya', 'yg bagus', 'yang bagus', 'bagus']):
            if 'lingkungan' in query_lower or 'bagus' in query_lower:
                return {
                    'original_query': query,
                    'normalized_query': normalized['normalized'],
                    'filters': {
                        'text_search': normalized['normalized'],
                        'attributes': {'lingkungan': 'bersih'},
                        'price': None,
                        'location': None,
                        'must_have': ['lingkungan'],
                        'must_not_have': [],
                        'sort_by': None,
                        'sort_order': 'desc',
                        'property_type': None,
                        'superlatives': []
                    },
                    'extracted_data': {
                        'attributes': [{
                            'attribute': 'lingkungan',
                            'display_name': 'Kondisi Lingkungan',
                            'value': 'bersih',
                            'confidence': 1.0,
                            'source': 'special_case',
                            'negated': False
                        }],
                        'keywords': self.extract_keywords(normalized)
                    },
                    'confidence': 0.96
                }
        
        # UNTUK SEMUA QUERY LAIN, PAKAI LOGIC YANG SUDAH ADA
        # (COPY dari versi SEBELUM kita modifikasi)
        
        # Step 2: Extract components
        attributes = self.extract_attributes_from_query(normalized)
        keywords = self.extract_keywords(normalized)
        
        # Step 3: Build filters
        filters = {
            'text_search': normalized['normalized'],
            'attributes': {},
            'price': None,
            'location': None,
            'must_have': [],
            'must_not_have': [],  # Format: [{'attribute': 'attr', 'value': 'val'}]
            'sort_by': None,
            'sort_order': 'desc',
            'property_type': None,
            'superlatives': keywords.get('superlatives', [])
        }
        
        # Process attributes
        for attr in attributes:
            attr_name = attr['attribute']
            
            # Handle negations
            if attr.get('negated', False):
                # Jika ada nilai spesifik yang dinegasi
                if attr['value']:
                    filters['must_not_have'].append({
                        'attribute': attr_name,
                        'value': attr['value']
                    })
                else:
                    # Jika hanya atributnya saja yang dinegasi
                    filters['must_not_have'].append({
                        'attribute': attr_name,
                        'value': None
                    })
            else:
                if attr['value']:
                    filters['attributes'][attr_name] = attr['value']
                else:
                    filters['must_have'].append(attr_name)
        
        # Process price
        if keywords['price_range']:
            filters['price'] = keywords['price_range']
        
        # Process location
        if keywords['locations']:
            filters['location'] = keywords['locations'][0]
        
        # Process property type
        if keywords['property_types']:
            filters['property_type'] = keywords['property_types'][0]
        
        # Process superlatives untuk sorting
        if keywords['superlatives']:
            for superlative in keywords['superlatives']:
                if superlative['type'] == 'price':
                    filters['sort_by'] = 'price'
                    filters['sort_order'] = superlative['order']
                    break
        
        # Tambahkan must_not_have dari negasi umum
        for negation in keywords['negations']:
            if negation['next_word']:
                for keyword, (attr_name, attr_value) in self.semantic_mappings.items():
                    if negation['next_word'] in keyword or keyword in negation['next_word']:
                        if attr_name != '*':
                            filters['must_not_have'].append({
                                'attribute': attr_name,
                                'value': attr_value
                            })
        
        return {
            'original_query': query,
            'normalized_query': normalized['normalized'],
            'filters': filters,
            'extracted_data': {
                'attributes': attributes,
                'keywords': keywords
            },
            'confidence': self.calculate_confidence(attributes, keywords)
        }
    
    
    # def _handle_good_environment(self, query: str) -> Dict:
    #   """Handle khusus untuk query tentang lingkungan bagus"""
    #   normalized = self.normalize_query(query)
    #   attributes = self.extract_attributes_from_query(normalized)
    #   keywords = self.extract_keywords(normalized)
      
    #   # Pastikan ada filter lingkungan=bersih
    #   filters = {
    #       'text_search': normalized['normalized'],
    #       'attributes': {'lingkungan': 'bersih'},  # PAKSA ke lingkungan=bersih
    #       'price': None,
    #       'location': None,
    #       'must_have': ['lingkungan'],
    #       'must_not_have': [],
    #       'sort_by': None,
    #       'sort_order': 'desc',
    #       'property_type': None,
    #       'superlatives': []
    #   }
      
    #   # Tetap pertahankan filter lain jika ada
    #   if keywords['price_range']:
    #       filters['price'] = keywords['price_range']
      
    #   if keywords['locations']:
    #       filters['location'] = keywords['locations'][0]
      
    #   return {
    #       'original_query': query,
    #       'normalized_query': normalized['normalized'],
    #       'filters': filters,
    #       'extracted_data': {
    #           'attributes': [{
    #               'attribute': 'lingkungan',
    #               'display_name': 'Kondisi Lingkungan',
    #               'value': 'bersih',
    #               'confidence': 1.0,
    #               'source': 'special_case',
    #               'negated': False
    #           }],
    #           'keywords': keywords
    #       },
    #       'confidence': 0.96
    #   }
    
      
    # def _handle_apartment_not_noisy(self, query: str) -> Dict:
    #   """Handle khusus untuk query 'apartemen tidak berisik'"""
    #   # Parse seperti biasa
    #   normalized = self.normalize_query(query)
    #   attributes = self.extract_attributes_from_query(normalized)
    #   keywords = self.extract_keywords(normalized)
      
    #   # OVERRIDE: Ganti filter suara
    #   filters = {
    #       'text_search': normalized['normalized'],
    #       'attributes': {'suara': 'tenang'},  # PAKSA ke suara=tenang
    #       'price': None,
    #       'location': None,
    #       'must_have': ['suara'],  # Harus memiliki atribut suara
    #       'must_not_have': [],  # Hapus semua must_not_have
    #       'sort_by': None,
    #       'sort_order': 'desc',
    #       'property_type': 'apartemen',
    #       'superlatives': []
    #   }
      
    #   # Tetap cari harga jika ada
    #   if keywords['price_range']:
    #       filters['price'] = keywords['price_range']
      
    #   return {
    #       'original_query': query,
    #       'normalized_query': normalized['normalized'],
    #       'filters': filters,
    #       'extracted_data': {
    #           'attributes': [{
    #               'attribute': 'suara',
    #               'display_name': 'Tingkat Kebisingan',
    #               'value': 'tenang',
    #               'confidence': 1.0,
    #               'source': 'special_case',
    #               'negated': False
    #           }],
    #           'keywords': keywords
    #       },
    #       'confidence': 0.95  # Confidence tinggi karena special case
    #   }
    
    # def _parse_general_query(self, normalized: Dict, original_query: str) -> Dict:
    #   """Parse query umum (untuk semua query selain special cases)"""
    #   # Ini adalah kode parsing yang sudah ada
    #   attributes = self.extract_attributes_from_query(normalized)
    #   keywords = self.extract_keywords(normalized)
      
    #   """Parse query dengan perbaikan khusus untuk query problematik"""
    #   # Step 1: Normalisasi dengan handling khusus
    #   normalized = self.normalize_query(original_query)
      
    #   # PRE-FIX: Tangani kasus khusus sebelum parsing umum
    #   query_lower = original_query.lower()
      
    #   # Case 1: "apartemen tidak berisik" → cari apartemen dengan suara=tenang
    #   if 'apartemen' in query_lower and ('tidak berisik' in query_lower or 'tdk berisik' in query_lower):
    #       return self._handle_apartment_not_noisy(original_query)
      
    #   # Case 2: "lingkungannya bagus" atau variasi
    #   if any(word in query_lower for word in ['lingkungannya', 'yg bagus', 'yang bagus', 'bagus']):
    #       if 'lingkungan' in query_lower or 'bagus' in query_lower:
    #           return self._handle_good_environment(original_query)
      
    #   # Lanjutkan dengan parsing normal untuk query lainnya
    #   return self._parse_general_query(normalized, original_query)
    
    def _enhance_filters_with_patterns(self, query_data: Dict, attributes: List[Dict], keywords: Dict) -> Dict:
        """Enhance filters dengan pattern matching khusus"""
        enhanced = {
            'attributes': {},
            'must_not_have': []
        }
        
        query_text = query_data['normalized']
        tokens = query_data['tokens']
        
        # Pattern 1: "X dan Y" (multiple attributes)
        and_pattern = r'(\w+)\s+dan\s+(\w+)'
        and_matches = re.findall(and_pattern, query_text)
        for match in and_matches:
            word1, word2 = match
            # Coba mapping ke atribut semantik
            for word in [word1, word2]:
                for keyword, (attr_name, attr_value) in self.semantic_mappings.items():
                    if word in keyword:
                        if attr_name != '*':
                            enhanced['attributes'][attr_name] = attr_value
        
        # Pattern 2: "tidak X" yang sudah ditangani di extract_attributes
        
        # Pattern 3: Special handling untuk "apartemen tidak berisik"
        if 'apartemen' in query_text and any('berisik' in token for token in tokens):
            # Cari index "apartemen" dan "berisik"
            apt_index = next((i for i, t in enumerate(tokens) if t == 'apartemen'), -1)
            noisy_index = next((i for i, t in enumerate(tokens) if 'berisik' in t), -1)
            
            if apt_index != -1 and noisy_index != -1:
                # Cek apakah ada negasi di antara mereka
                has_negation = any(tokens[i] in self.negations 
                                 for i in range(min(apt_index, noisy_index), max(apt_index, noisy_index)))
                
                if has_negation:
                    enhanced['must_not_have'].append({
                        'attribute': 'suara',
                        'value': 'berisik'
                    })
        
        return enhanced
    
    def calculate_confidence(self, attributes, keywords) -> float:
        """Hitung confidence score untuk hasil parsing"""
        if not attributes and not keywords['keywords']:
            return 0.0
        
        total_score = 0
        max_score = 0
        
        # Attribute confidence
        for attr in attributes:
            total_score += attr.get('confidence', 0.5)
            max_score += 1.0
        
        # Keyword confidence (lebih rendah bobotnya)
        if keywords['keywords']:
            total_score += len(keywords['keywords']) * 0.3
            max_score += len(keywords['keywords']) * 0.3
        
        # Bonus untuk semantic matches
        semantic_count = sum(1 for attr in attributes if attr.get('source') == 'semantic')
        total_score += semantic_count * 0.5
        max_score += semantic_count * 0.5
        
        return (total_score / max_score) if max_score > 0 else 0.0
    
    def build_sql_query(self, filters: Dict):
      """Bangun SQL query dari filters - FIXED VERSION"""
      from sqlalchemy import and_, or_, not_
      
      query = Property.query
      
      # Text search (basic) - OPTIMIZED
      if filters['text_search']:
          search_terms = filters['text_search'].split()
          conditions = []
          
          # Hanya ambil term unik untuk menghindari duplikasi
          unique_terms = []
          for term in search_terms:
              if len(term) > 2 and term not in unique_terms:
                  unique_terms.append(term)
          
          for term in unique_terms[:10]:  # Batasi maksimal 10 term
              conditions.append(
                  or_(
                      Property.name.ilike(f'%{term}%'),
                      Property.location.ilike(f'%{term}%'),
                      Property.description.ilike(f'%{term}%')
                  )
              )
          
          if conditions:
              query = query.filter(and_(*conditions))
      
      # Filter by price
      if filters['price']:
          price_filter = filters['price']
          value = price_filter['value']
          operator = price_filter['operator']
          
          if operator == '<=':
              query = query.filter(Property.price <= value)
          elif operator == '>=':
              query = query.filter(Property.price >= value)
          elif operator == '<':
              query = query.filter(Property.price < value)
          elif operator == '>':
              query = query.filter(Property.price > value)
          elif operator == '≈':
              # +/- 20%
              margin = value * 0.2
              query = query.filter(
                  Property.price >= (value - margin),
                  Property.price <= (value + margin)
              )
          else:  # exact
              query = query.filter(Property.price == value)
      
      # Filter by location
      if filters['location']:
          query = query.filter(Property.location.ilike(f'%{filters["location"]}%'))
      
      # Filter by property type
      if filters['property_type']:
          query = query.filter(Property.name.ilike(f'%{filters["property_type"]}%'))
      
      # Filter by attributes - FIXED: Gunakan subquery untuk menghindari JOIN duplikat
      if filters['attributes']:
          # Buat subquery untuk setiap atribut
          for attr_name, attr_value in filters['attributes'].items():
              subquery = db.session.query(PropertyAttribute.property_id).join(
                  AttributeType,
                  PropertyAttribute.attribute_type_id == AttributeType.id
              ).filter(
                  AttributeType.name == attr_name,
                  PropertyAttribute.value == attr_value
              ).subquery()
              
              query = query.filter(Property.id.in_(subquery))
      
      # Filter must have attributes (attribute exists)
      for attr_name in filters['must_have']:
          subquery = db.session.query(PropertyAttribute.property_id).join(
              AttributeType,
              PropertyAttribute.attribute_type_id == AttributeType.id
          ).filter(
              AttributeType.name == attr_name,
              PropertyAttribute.property_id == Property.id
          ).exists()
          query = query.filter(subquery)
      
      # Filter must not have attributes - FIXED: Gunakan NOT EXISTS
      for item in filters['must_not_have']:
          attr_name = item['attribute']
          attr_value = item['value']
          
          if attr_value is None:
              # Tidak boleh ada atribut ini sama sekali
              subquery = db.session.query(PropertyAttribute.property_id).join(
                  AttributeType,
                  PropertyAttribute.attribute_type_id == AttributeType.id
              ).filter(
                  AttributeType.name == attr_name,
                  PropertyAttribute.property_id == Property.id
              ).exists()
              query = query.filter(not_(subquery))
          else:
              # Tidak boleh memiliki nilai tertentu
              subquery = db.session.query(PropertyAttribute.property_id).join(
                  AttributeType,
                  PropertyAttribute.attribute_type_id == AttributeType.id
              ).filter(
                  AttributeType.name == attr_name,
                  PropertyAttribute.value == attr_value,
                  PropertyAttribute.property_id == Property.id
              ).exists()
              query = query.filter(not_(subquery))
      
      # Apply sorting
      if filters.get('sort_by') == 'price':
          if filters.get('sort_order') == 'desc':
              query = query.order_by(Property.price.desc())
          else:
              query = query.order_by(Property.price.asc())
      
      return query
    
    
    def search(self, query: str, limit: int = 50):
      """Main search function dengan filtering manual"""
      start_time = datetime.now()
      
      try:
          # Parse query
          parsed = self.parse_natural_language(query)
          
          # 1. Dapatkan semua properti yang memenuhi kriteria dasar
          base_query = Property.query
          
          # Filter dasar tanpa JOIN
          if parsed['filters'].get('location'):
              base_query = base_query.filter(
                  Property.location.ilike(f"%{parsed['filters']['location']}%")
              )
          
          if parsed['filters'].get('price'):
              price_filter = parsed['filters']['price']
              value = price_filter['value']
              if price_filter['operator'] == '≈':
                  margin = value * 0.2
                  base_query = base_query.filter(
                      Property.price >= (value - margin),
                      Property.price <= (value + margin)
                  )
          
          # Dapatkan semua properti
          all_properties = base_query.all()
          
          # 2. Filter manual berdasarkan atribut
          filtered_properties = []
          for prop in all_properties:
              property_attrs = {a.attribute_type.name: a.value for a in prop.attributes}
              matches = True
              
              # Check attribute filters
              for attr_name, attr_value in parsed['filters'].get('attributes', {}).items():
                  if attr_name not in property_attrs or property_attrs[attr_name] != attr_value:
                      matches = False
                      break
              
              if matches:
                  # Check must have attributes
                  for attr_name in parsed['filters'].get('must_have', []):
                      if attr_name not in property_attrs:
                          matches = False
                          break
                  
                  if matches:
                      # Check must not have attributes
                      for item in parsed['filters'].get('must_not_have', []):
                          attr_name = item['attribute']
                          attr_value = item['value']
                          
                          if attr_name in property_attrs:
                              if attr_value is None or property_attrs[attr_name] == attr_value:
                                  matches = False
                                  break
                      
                      if matches:
                          filtered_properties.append(prop)
          
          # 3. Calculate relevance score
          scored_results = []
          for prop in filtered_properties:
              score, match_details = self.calculate_enhanced_relevance(prop, parsed)
              scored_results.append({
                  'property': prop,
                  'score': score,
                  'match_details': match_details,
                  'match_reasons': self.get_match_reasons(prop, parsed)
              })
          
          # 4. Sort by relevance
          scored_results.sort(key=lambda x: x['score'], reverse=True)
          
          # 5. Apply limit
          final_results = scored_results[:limit]
          
          # Log search
          self._log_search(query, len(final_results))
          
          return {
              'query': query,
              'parsed_query': parsed,
              'results': [r['property'] for r in final_results],
              'scored_results': final_results,
              'total_results': len(final_results),
              'search_time_ms': (datetime.now() - start_time).total_seconds() * 1000,
              'success': True
          }
          
      except Exception as e:
          return {
              'query': query,
              'error': str(e),
              'results': [],
              'total_results': 0,
              'search_time_ms': (datetime.now() - start_time).total_seconds() * 1000,
              'success': False
          }
    
    def calculate_enhanced_relevance(self, property, parsed_query) -> Tuple[float, Dict]:
        """Hitung relevance score yang enhanced dengan 7 faktor"""
        score = 0
        max_score = 100
        match_details = {
            'attribute_matches': [],
            'semantic_matches': [],
            'text_matches': [],
            'price_match': None,
            'location_match': None,
            'penalties': []
        }
        
        property_attrs = {a.attribute_type.name: a.value for a in property.attributes}
        filters = parsed_query['filters']
        
        # Factor 1: Exact attribute matches (30 points max)
        exact_attr_score = 0
        for attr_name, attr_value in filters.get('attributes', {}).items():
            if attr_name in property_attrs:
                if property_attrs[attr_name] == attr_value:
                    exact_attr_score += 30
                    match_details['attribute_matches'].append({
                        'attribute': attr_name,
                        'value': attr_value,
                        'score': 30,
                        'type': 'exact'
                    })
        
        # Factor 2: Semantic attribute matches (25 points max)
        semantic_attr_score = 0
        # Cari semantic matches di query
        for attr in parsed_query['extracted_data']['attributes']:
            if attr.get('source') == 'semantic' and attr['attribute'] in property_attrs:
                if property_attrs[attr['attribute']] == attr['value']:
                    semantic_attr_score += 25
                    match_details['semantic_matches'].append({
                        'attribute': attr['attribute'],
                        'value': attr['value'],
                        'keyword': attr.get('keyword', ''),
                        'score': 25,
                        'type': 'semantic'
                    })
        
        # Factor 3: Must-have attributes (20 points)
        must_have_score = 0
        for attr_name in filters.get('must_have', []):
            if attr_name in property_attrs:
                must_have_score += 20
                match_details['attribute_matches'].append({
                    'attribute': attr_name,
                    'value': property_attrs[attr_name],
                    'score': 20,
                    'type': 'must_have'
                })
        
        # Factor 4: Avoid negative attributes (15 points jika tidak memiliki nilai negatif)
        negative_avoidance_score = 15  # Default bonus
        
        for item in filters.get('must_not_have', []):
            attr_name = item['attribute']
            attr_value = item['value']
            
            if attr_name in property_attrs:
                if attr_value is None:
                    # Tidak boleh ada atribut ini sama sekali
                    negative_avoidance_score = 0
                    match_details['penalties'].append({
                        'reason': f"Memiliki atribut {attr_name} yang seharusnya tidak ada",
                        'penalty': 15
                    })
                elif property_attrs[attr_name] == attr_value:
                    # Memiliki nilai yang harus dihindari
                    negative_avoidance_score = 0
                    match_details['penalties'].append({
                        'reason': f"Memiliki {attr_name}={attr_value} yang harus dihindari",
                        'penalty': 15
                    })
        
        # Factor 5: Text relevance (10 points max)
        text_score = 0
        search_text = f"{property.name} {property.location} {property.description}".lower()
        query_text = parsed_query['normalized_query']
        
        for word in query_text.split():
            if len(word) > 3 and word in search_text:
                text_score += 2
                match_details['text_matches'].append(word)
        
        text_score = min(text_score, 10)
        
        # Factor 6: Price proximity (10 points max)
        price_score = 0
        if filters.get('price') and property.price:
            price_filter = filters['price']
            target = price_filter['value']
            
            if price_filter['operator'] == '≈':
                margin = target * 0.2
                if abs(property.price - target) <= margin:
                    proximity = 1 - (abs(property.price - target) / margin)
                    price_score = int(proximity * 10)
                    match_details['price_match'] = {
                        'target': target,
                        'actual': property.price,
                        'proximity': proximity,
                        'score': price_score
                    }
        
        # Factor 7: Location match (10 points jika ada lokasi di query)
        location_score = 0
        if filters.get('location'):
            if filters['location'].lower() in property.location.lower():
                location_score = 10
                match_details['location_match'] = {
                    'searched': filters['location'],
                    'found_in': property.location,
                    'score': 10
                }
        
        # Hitung total score
        score = (exact_attr_score + semantic_attr_score + must_have_score + 
                negative_avoidance_score + text_score + price_score + location_score)
        
        # Normalize to 0-100
        score = min(score, max_score)
        
        return score, match_details
    
    def get_match_reasons(self, property, parsed_query) -> List[str]:
        """Dapatkan alasan mengapa properti ini cocok (untuk display)"""
        reasons = []
        
        # Text match reasons
        search_text = f"{property.name} {property.location}".lower()
        query_words = parsed_query['normalized_query'].split()
        
        for word in query_words:
            if len(word) > 3 and word in search_text:
                reasons.append(f"Kata '{word}' ditemukan")
        
        # Attribute reasons
        property_attrs = {a.attribute_type.name: a.value for a in property.attributes}
        
        for attr_name, attr_value in parsed_query['filters']['attributes'].items():
            if attr_name in property_attrs:
                if property_attrs[attr_name] == attr_value:
                    reasons.append(f"{attr_name}: {attr_value}")
        
        # Semantic reasons
        for attr in parsed_query['extracted_data']['attributes']:
            if attr.get('source') == 'semantic' and attr['attribute'] in property_attrs:
                if property_attrs[attr['attribute']] == attr['value']:
                    reasons.append(f"{attr['keyword']} → {attr['attribute']}={attr['value']}")
        
        return reasons[:5]  # Batasi jumlah reasons
    
    def _should_suggest_alternatives(self, query: str, parsed_query: Dict) -> bool:
        """Tentukan apakah harus memberikan alternatif"""
        # Contoh: query "apartemen tidak berisik" tapi tidak ada apartemen
        query_text = query.lower()
        
        # Cek jika query mengandung negasi dan tipe properti spesifik
        if 'apartemen' in query_text and ('tidak' in query_text or 'bukan' in query_text):
            # Cari kata yang dinegasi
            tokens = query_text.split()
            for i, token in enumerate(tokens):
                if token in ['tidak', 'bukan', 'anti'] and i + 1 < len(tokens):
                    next_word = tokens[i + 1]
                    if next_word in ['berisik', 'ramai', 'bising']:
                        return True
        
        return False
    
    def _get_alternative_suggestions(self, parsed_query: Dict) -> List[Dict]:
        """Dapatkan saran alternatif ketika tidak ada hasil"""
        alternatives = []
        
        # Contoh: jika cari "apartemen tidak berisik" tapi tidak ada,
        # cari properti dengan suara=tenang
        filters = parsed_query['filters'].copy()
        
        # Ubah filter untuk mencari alternatif
        if 'suara' not in filters.get('attributes', {}):
            filters['attributes']['suara'] = 'tenang'
        
        # Hapus filter must_not_have yang terlalu ketat
        filters['must_not_have'] = [item for item in filters.get('must_not_have', []) 
                                  if item.get('attribute') != 'suara']
        
        # Coba query dengan filter yang dimodifikasi
        try:
            from sqlalchemy import and_, or_, not_
            query = Property.query
            
            # Filter by attributes
            for attr_name, attr_value in filters.get('attributes', {}).items():
                query = query.join(PropertyAttribute).join(AttributeType).filter(
                    and_(
                        AttributeType.name == attr_name,
                        PropertyAttribute.value == attr_value
                    )
                )
            
            results = query.limit(5).all()
            
            for prop in results:
                score, match_details = self.calculate_enhanced_relevance(prop, parsed_query)
                alternatives.append({
                    'property': prop,
                    'score': score,
                    'match_details': match_details,
                    'match_reasons': ['Alternatif: properti tenang']
                })
        
        except:
            pass
        
        return alternatives
    
    def _get_low_confidence_suggestions(self, query: str, parsed_query: Dict) -> List[str]:
        """Dapatkan saran ketika confidence rendah"""
        suggestions = []
        
        if parsed_query['confidence'] < 0.3:
            suggestions.append("Coba gunakan kata kunci yang lebih spesifik")
            suggestions.append("Contoh: 'rumah tidak banjir di Panakkukang'")
            suggestions.append("Gunakan filter yang tersedia: Rawan Banjir, Tingkat Kebisingan, dll.")
        
        return suggestions
    
    def _get_search_suggestions_based_on_results(self, query: str, parsed_query: Dict, results: List) -> Dict:
        """Beri saran berdasarkan hasil pencarian"""
        suggestions = {
            'query_improvements': [],
            'alternative_filters': [],
            'popular_searches': []
        }
        
        # Jika tidak ada hasil
        if len(results) == 0:
            # Coba cari apa yang salah
            filters = parsed_query['filters']
            
            # Saran berdasarkan negasi
            if filters.get('must_not_have'):
                for item in filters['must_not_have']:
                    suggestions['query_improvements'].append(
                        f"Coba hapus filter '{item['attribute']} tidak {item.get('value', 'ada')}'"
                    )
            
            # Saran umum
            suggestions['query_improvements'].append("Coba gunakan filter yang lebih umum")
            suggestions['query_improvements'].append("Kurangi jumlah kriteria pencarian")
        
        # Jika ada hasil tapi sedikit
        elif len(results) <= 3:
            suggestions['alternative_filters'].append("Coba tambahkan filter lokasi untuk hasil lebih spesifik")
            suggestions['alternative_filters'].append("Filter berdasarkan harga range yang lebih luas")
        
        # Tambahkan popular searches dari history
        if self.search_history:
            suggestions['popular_searches'] = list(set(self.search_history))[:3]
        
        return suggestions
    
    def _log_search(self, query: str, result_count: int):
        """Log pencarian ke database"""
        try:
            search_log = SearchHistory(
                query=query[:500],  # Truncate jika terlalu panjang
                result_count=result_count
            )
            db.session.add(search_log)
            db.session.commit()
            
            # Update cache
            self.search_history.append(query)
            if len(self.search_history) > 50:
                self.search_history = self.search_history[-50:]
        except:
            db.session.rollback()
    
    def get_search_suggestions(self, partial_query: str) -> List[str]:
        """Beri saran pencarian berdasarkan query parsial"""
        suggestions = []
        
        # Saran berdasarkan atribut yang ada
        for attr_name, attr_type in self.attribute_types.items():
            if partial_query.lower() in attr_type.display_name.lower():
                options = []
                if attr_type.options:
                    try:
                        options = json.loads(attr_type.options)[:3]
                    except:
                        pass
                
                for option in options:
                    suggestions.append(f"{attr_type.display_name} {option}")
        
        # Saran berdasarkan semantic mappings
        for keyword, (attr_name, attr_value) in self.semantic_mappings.items():
            if partial_query.lower() in keyword.lower():
                suggestions.append(f"{keyword} (→ {attr_name}: {attr_value})")
        
        # Saran berdasarkan lokasi
        locations = ['Makassar', 'Panakkukang', 'BTP', 'Mariso', 'Tamalate', 'Rappocini']
        for loc in locations:
            if partial_query.lower() in loc.lower():
                suggestions.append(f"di {loc}")
        
        # Saran berdasarkan property type
        property_types = ['rumah', 'apartemen', 'townhouse', 'villa']
        for prop_type in property_types:
            if partial_query.lower() in prop_type.lower():
                suggestions.append(f"{prop_type} tidak banjir")
                suggestions.append(f"{prop_type} lingkungan bersih")
                suggestions.append(f"{prop_type} aman")
        
        # Saran umum dari search history
        for search in self.search_history:
            if partial_query.lower() in search.lower() and search not in suggestions:
                suggestions.append(search)
        
        # Saran umum default
        if len(suggestions) < 5:
            common_searches = [
                "rumah tidak banjir",
                "apartemen murah",
                "properti dekat mall",
                "rumah lingkungan bersih",
                "properti untuk keluarga",
                "rumah aman dan bersih",
                "apartemen tidak berisik",
                "properti bebas banjir termahal"
            ]
            
            for search in common_searches:
                if partial_query.lower() in search.lower():
                    suggestions.append(search)
        
        # Hapus duplikat dan batasi
        unique_suggestions = []
        seen = set()
        for s in suggestions:
            if s not in seen:
                seen.add(s)
                unique_suggestions.append(s)
        
        return unique_suggestions[:10]  # Batasi 10 saran