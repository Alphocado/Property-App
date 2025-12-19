# app/utils/search_engine.py
import re
import json
from datetime import datetime
from rapidfuzz import fuzz, process
import Levenshtein
from typing import Dict, List, Tuple, Optional
from app.models import db, Property, AttributeType, PropertyAttribute

class SmartSearchEngine:
    def __init__(self):
        self.threshold = 85  # Similarity threshold (0-100)
        self.synonyms_cache = {}
        self.attribute_cache = {}
        self._load_data()
    
    def _load_data(self):
        """Load semua data yang diperlukan untuk pencarian"""
        # Load attribute types
        self.attribute_types = {at.name: at for at in AttributeType.query.all()}
        
        # Load sinonim bawaan
        self._load_default_synonyms()
        
        # Cache untuk performa
        self._build_search_index()
    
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
        }
        
        # Negations
        self.negations = ['tidak', 'bukan', 'jangan', 'tanpa', 'non']
        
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
            'min': '>='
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
        }
        
        words = query.split()
        normalized_words = []
        for word in words:
            if word in abbreviation_map:
                normalized_words.append(abbreviation_map[word])
            else:
                normalized_words.append(word)
        
        return {
            'original': query,
            'normalized': ' '.join(normalized_words),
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
        
        # Cari atribut yang disebutkan
        for i, token in enumerate(tokens):
            # Cek jika token adalah nama atribut
            for attr_name, attr_type in self.attribute_types.items():
                # Cari kemiripan
                match = self.find_similar_keywords(token, [attr_name, attr_type.display_name.lower()])
                if match:
                    keyword, score = match
                    
                    # Cari nilai atribut (kata berikutnya)
                    value = None
                    if i + 1 < len(tokens):
                        next_token = tokens[i + 1]
                        
                        # Cek jika nilai ada dalam options
                        if attr_type.options:
                            try:
                                options = json.loads(attr_type.options)
                                value_match = self.find_similar_keywords(next_token, options)
                                if value_match:
                                    value, _ = value_match
                            except:
                                pass
                    
                    attributes.append({
                        'attribute': attr_name,
                        'display_name': attr_type.display_name,
                        'value': value,
                        'confidence': score / 100,
                        'position': i
                    })
        
        return attributes
    
    def extract_keywords(self, query_data: Dict) -> Dict:
        """Extract keywords dan intent dari query"""
        result = {
            'locations': [],
            'price_range': None,
            'keywords': [],
            'negations': [],
            'comparisons': []
        }
        
        tokens = query_data['tokens']
        
        # Pattern matching untuk berbagai tipe
        for i, token in enumerate(tokens):
            # Lokasi (sederhana: cek jika mengandung nama wilayah Makassar)
            makassar_areas = ['makassar', 'panakkukang', 'btp', 'mariso', 'wajo', 'rappocini', 
                            'tamalate', 'manggala', 'tallo', 'ujung pandang']
            
            for area in makassar_areas:
                if token == area or area in token:
                    result['locations'].append(area)
            
            # Harga pattern
            price_patterns = [
                (r'(\d+)\s*juta', lambda m: int(m.group(1)) * 1000000),
                (r'(\d+)\s*m', lambda m: int(m.group(1)) * 1000000),
                (r'rp\s*(\d+)', lambda m: int(m.group(1))),
                (r'(\d+)\s*ribu', lambda m: int(m.group(1)) * 1000),
            ]
            
            for pattern, converter in price_patterns:
                match = re.search(pattern, token)
                if match:
                    price_value = converter(match)
                    
                    # Cek kata sebelum/sesudah untuk konteks
                    context = '='
                    if i > 0 and tokens[i-1] in ['kurang', 'dibawah', 'max']:
                        context = '<='
                    elif i > 0 and tokens[i-1] in ['lebih', 'diatas', 'min']:
                        context = '>='
                    elif i > 0 and tokens[i-1] in ['sekitar']:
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
            
            # Keywords umum
            if len(token) > 2:  # Abaikan kata terlalu pendek
                result['keywords'].append(token)
        
        return result
    
    def parse_natural_language(self, query: str) -> Dict:
        """Parse query natural language menjadi structured filters"""
        # Step 1: Normalisasi
        normalized = self.normalize_query(query)
        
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
            'must_not_have': []
        }
        
        # Process attributes
        for attr in attributes:
            attr_name = attr['attribute']
            
            # Handle negations
            is_negated = False
            for negation in keywords['negations']:
                if abs(negation['position'] - attr['position']) <= 2:
                    is_negated = True
                    break
            
            if is_negated:
                filters['must_not_have'].append(attr_name)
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
            filters['location'] = keywords['locations'][0]  # Ambil pertama
        
        # Process comparisons
        for comp in keywords['comparisons']:
            # Untuk sekarang, kita handle khusus untuk harga
            if comp['position'] + 1 < len(normalized['tokens']):
                next_word = normalized['tokens'][comp['position'] + 1]
                if 'juta' in next_word or 'm' in next_word:
                    # Ini perbandingan harga
                    pass
        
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
    
    def calculate_confidence(self, attributes, keywords) -> float:
        """Hitung confidence score untuk hasil parsing"""
        if not attributes and not keywords['keywords']:
            return 0.0
        
        total_score = 0
        max_score = 0
        
        # Attribute confidence
        for attr in attributes:
            total_score += attr['confidence']
            max_score += 1.0
        
        # Keyword confidence (lebih rendah bobotnya)
        if keywords['keywords']:
            total_score += len(keywords['keywords']) * 0.3
            max_score += len(keywords['keywords']) * 0.3
        
        return (total_score / max_score) if max_score > 0 else 0.0
    
    def build_sql_query(self, filters: Dict):
        """Bangun SQL query dari filters"""
        from sqlalchemy import and_, or_, not_
        
        query = Property.query
        
        # Text search (basic)
        if filters['text_search']:
            search_terms = filters['text_search'].split()
            conditions = []
            for term in search_terms:
                if len(term) > 2:  # Abaikan kata terlalu pendek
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
        
        # Filter by attributes
        for attr_name, attr_value in filters['attributes'].items():
            # Join dengan PropertyAttribute
            query = query.join(PropertyAttribute).join(AttributeType).filter(
                and_(
                    AttributeType.name == attr_name,
                    PropertyAttribute.value == attr_value
                )
            )
        
        # Filter must have attributes (attribute exists)
        for attr_name in filters['must_have']:
            subquery = PropertyAttribute.query.join(AttributeType).filter(
                AttributeType.name == attr_name,
                PropertyAttribute.property_id == Property.id
            ).exists()
            query = query.filter(subquery)
        
        # Filter must not have attributes
        for attr_name in filters['must_not_have']:
            subquery = PropertyAttribute.query.join(AttributeType).filter(
                AttributeType.name == attr_name,
                PropertyAttribute.property_id == Property.id
            ).exists()
            query = query.filter(not_(subquery))
        
        return query
    
    def search(self, query: str, limit: int = 50):
        """Main search function"""
        start_time = datetime.now()
        
        try:
            # Parse query
            parsed = self.parse_natural_language(query)
            
            # Build and execute query
            db_query = self.build_sql_query(parsed['filters'])
            results = db_query.limit(limit).all()
            
            # Calculate relevance score for each result
            scored_results = []
            for prop in results:
                score = self.calculate_relevance(prop, parsed)
                scored_results.append({
                    'property': prop,
                    'score': score,
                    'match_reasons': self.get_match_reasons(prop, parsed)
                })
            
            # Sort by relevance score
            scored_results.sort(key=lambda x: x['score'], reverse=True)
            
            # Log search history
            self._log_search(query, len(scored_results))
            
            return {
                'query': query,
                'parsed_query': parsed,
                'results': [r['property'] for r in scored_results],
                'scored_results': scored_results,
                'total_results': len(scored_results),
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
    
    def calculate_relevance(self, property, parsed_query) -> float:
        """Hitung relevance score untuk properti"""
        score = 0.0
        max_score = 100.0
        
        # Text match score
        search_text = f"{property.name} {property.location} {property.description}".lower()
        query_text = parsed_query['normalized_query']
        
        # Simple text matching score
        for word in query_text.split():
            if word in search_text:
                score += 5
        
        # Attribute match score
        property_attrs = {a.attribute_type.name: a.value for a in property.attributes}
        
        for attr_name, attr_value in parsed_query['filters']['attributes'].items():
            if attr_name in property_attrs and property_attrs[attr_name] == attr_value:
                score += 20
        
        # Must have attributes
        for attr_name in parsed_query['filters']['must_have']:
            if attr_name in property_attrs:
                score += 15
        
        # Must not have attributes (penalty jika ada)
        for attr_name in parsed_query['filters']['must_not_have']:
            if attr_name in property_attrs:
                score -= 25
        
        # Price proximity score
        if parsed_query['filters']['price'] and property.price:
            price_filter = parsed_query['filters']['price']
            if price_filter['operator'] == '≈':
                target = price_filter['value']
                margin = target * 0.2
                if abs(property.price - target) <= margin:
                    score += 30
        
        # Normalize score
        return min(max(score, 0), max_score) / max_score * 100
    
    def get_match_reasons(self, property, parsed_query) -> List[str]:
        """Dapatkan alasan mengapa properti ini cocok"""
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
        
        return reasons[:5]  # Batasi jumlah reasons
    
    def _log_search(self, query: str, result_count: int):
        """Log pencarian ke database"""
        try:
            from app.models import SearchHistory
            search_log = SearchHistory(
                query=query[:500],  # Truncate jika terlalu panjang
                result_count=result_count
            )
            db.session.add(search_log)
            db.session.commit()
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
        
        # Saran berdasarkan lokasi
        locations = ['Makassar', 'Panakkukang', 'BTP', 'Mariso', 'Tamalate']
        for loc in locations:
            if partial_query.lower() in loc.lower():
                suggestions.append(f"di {loc}")
        
        # Saran umum
        common_searches = [
            "rumah tidak banjir",
            "apartemen murah",
            "properti dekat mall",
            "rumah lingkungan bersih",
            "properti untuk keluarga"
        ]
        
        for search in common_searches:
            if partial_query.lower() in search.lower():
                suggestions.append(search)
        
        return suggestions[:10]  # Batasi 10 saran