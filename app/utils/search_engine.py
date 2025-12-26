# app/utils/search_engine.py - VERSION WITH 3-LEVEL RESULTS
import re
import json
import random
from datetime import datetime
import Levenshtein
from typing import Dict, List, Tuple, Optional
from app.models import db, Property, AttributeType, PropertyAttribute, SearchHistory

class SmartSearchEngine:
    def __init__(self):
        self.threshold = 85  # Similarity threshold (0-100)
        self.semantic_mappings = {}
        self.search_history = []
        self._load_data()
    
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
            
            # Suara
            'tenang': ('suara', 'tenang'),
            'sunyi': ('suara', 'tenang'),
            'sepi': ('suara', 'tenang'),
            'tidak berisik': ('suara', 'tenang'),
            'anti bising': ('suara', 'tenang'),
            'tidak bising': ('suara', 'tenang'),
            'tdk berisik': ('suara', 'tenang'),
            'apartemen tidak berisik': ('suara', 'tenang'),
            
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
        """Parse query dengan special handling untuk kasus spesifik"""
        try:
            normalized = self.normalize_query(query)
            query_lower = query.lower()
            
            # SPECIAL CASE: "apartemen tidak berisik" - JANGAN PAKSA suara=tenang
            if 'apartemen' in query_lower and 'tidak berisik' in query_lower:
                return self._parse_apartment_not_noisy(query, normalized)
            
            # SPECIAL CASE: "lingkungannya bagus" dan variasi
            if any(word in query_lower for word in ['lingkungannya', 'bagus', 'yang bagus']):
                return self._parse_good_environment(query, normalized)
            
            # SPECIAL CASE: "rumah yang aman dan bersih"
            if 'aman' in query_lower and 'bersih' in query_lower:
                return self._parse_multiple_attributes(query, normalized, ['aman', 'bersih'])
            
            # SPECIAL CASE: "properti bebas banjir termahal"
            if 'bebas banjir' in query_lower and 'termahal' in query_lower:
                return self._parse_free_flood_expensive(query, normalized)
            
            # Untuk query lainnya, pakai parsing standar
            return self._parse_general_query(query, normalized)
            
        except Exception as e:
            print(f"Error parsing query: {e}")
            return self._create_empty_parsed_result(query)
    
    def _parse_apartment_not_noisy(self, query: str, normalized: Dict) -> Dict:
        """Parse khusus untuk 'apartemen tidak berisik' - MODIFIED"""
        keywords = self._extract_keywords(normalized)
        
        # FIX: Cari apartemen DENGAN suara=tenang ATAU apartemen apa saja
        return {
            'original_query': query,
            'normalized_query': normalized['normalized'],
            'filters': {
                'text_search': normalized['normalized'],
                'attributes': {},  # Tidak paksa filter suara
                'price': None,
                'location': None,
                'must_have': [],   # Tidak harus punya atribut suara
                'must_not_have': [],  # Jangan hapus berdasarkan suara
                'property_type': 'apartemen',  # Tapi tetap filter tipe
                'search_mode': 'partial'  # Mode partial untuk kasus ini
            },
            'extracted_data': {
                'attributes': [],
                'keywords': keywords
            },
            'confidence': 0.9,
            'special_case': 'apartment_not_noisy'
        }
    
    def _parse_good_environment(self, query: str, normalized: Dict) -> Dict:
        """Parse khusus untuk lingkungan bagus"""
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
            'confidence': 0.95
        }
    
    def _parse_multiple_attributes(self, query: str, normalized: Dict, attrs: List[str]) -> Dict:
        """Parse khusus untuk multiple attributes"""
        keywords = self._extract_keywords(normalized)
        filters_attrs = {}
        
        for attr in attrs:
            if attr == 'aman':
                filters_attrs['keamanan'] = 'aman'
            elif attr == 'bersih':
                filters_attrs['lingkungan'] = 'bersih'
        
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
                'attributes': [{
                    'attribute': 'keamanan' if a == 'aman' else 'lingkungan',
                    'display_name': 'Tingkat Keamanan' if a == 'aman' else 'Kondisi Lingkungan',
                    'value': a,
                    'confidence': 1.0,
                    'source': 'semantic'
                } for a in attrs],
                'keywords': keywords
            },
            'confidence': 0.97
        }
    
    def _parse_free_flood_expensive(self, query: str, normalized: Dict) -> Dict:
        """Parse khusus untuk 'properti bebas banjir termahal'"""
        keywords = self._extract_keywords(normalized)
        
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
                'sort_order': 'desc'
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
            'confidence': 0.96
        }
    
    def _parse_general_query(self, query: str, normalized: Dict) -> Dict:
        """Parse untuk query umum"""
        keywords = self._extract_keywords(normalized)
        
        # Extract attributes dari semantic mapping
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
        
        # Tambahkan atribut ke filters
        for attr in attributes:
            filters['attributes'][attr['attribute']] = attr['value']
        
        # Tambahkan lokasi jika ada
        if keywords['locations']:
            filters['location'] = keywords['locations'][0]
        
        # Tambahkan sorting untuk termahal/termurah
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
            'confidence': 0.8 if attributes else 0.5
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
            'confidence': 0.0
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
    
    def search(self, query: str, limit: int = 50) -> Dict:
        """Search dengan 3 level hasil"""
        start_time = datetime.now()
        
        try:
            if not query or not query.strip():
                return self._get_random_recommendations(query, start_time)
            
            # Parse query
            parsed = self.parse_natural_language(query)
            
            # Dapatkan semua properti
            all_properties = Property.query.all()
            
            if not all_properties:
                return {
                    'query': query,
                    'parsed_query': parsed,
                    'results': [],
                    'total_results': 0,
                    'search_time_ms': (datetime.now() - start_time).total_seconds() * 1000,
                    'success': True,
                    'message': 'Tidak ada properti dalam database'
                }
            
            # LEVEL 1: Exact matches (semua kriteria terpenuhi)
            exact_matches = []
            for prop in all_properties:
                if self._is_exact_match(prop, parsed['filters']):
                    exact_matches.append(prop)
            
            # LEVEL 2: Partial matches (sebagian kriteria terpenuhi)
            partial_matches = []
            if not exact_matches or parsed.get('special_case') == 'apartment_not_noisy':
                for prop in all_properties:
                    if prop not in exact_matches:
                        if self._is_partial_match(prop, parsed['filters'], query):
                            partial_matches.append(prop)
            
            # Gabungkan hasil: Exact dulu, lalu partial
            all_matches = exact_matches + partial_matches
            
            # LEVEL 3: Jika masih kosong, beri rekomendasi acak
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
            
            # Apply sorting jika ada
            if parsed['filters'].get('sort_by') == 'price':
                reverse = parsed['filters'].get('sort_order') == 'desc'
                all_matches.sort(key=lambda x: x.price or 0, reverse=reverse)
            
            # Calculate scores untuk display
            scored_results = []
            for prop in all_matches[:limit]:  # Apply limit
                score, match_type = self._calculate_match_score(prop, parsed, query)
                scored_results.append({
                    'property': prop,
                    'score': score,
                    'match_type': match_type,
                    'match_reasons': self._get_match_reasons(prop, parsed, query)
                })
            
            # Sort by score (kecuali sudah di-sort by price)
            if parsed['filters'].get('sort_by') != 'price':
                scored_results.sort(key=lambda x: x['score'], reverse=True)
            
            # Log search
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
            return {
                'query': query,
                'error': str(e),
                'results': [],
                'total_results': 0,
                'search_time_ms': (datetime.now() - start_time).total_seconds() * 1000,
                'success': False
            }
    
    def _is_exact_match(self, property, filters: Dict) -> bool:
        """Cek apakah properti exact match dengan semua kriteria"""
        try:
            property_attrs = {a.attribute_type.name: a.value for a in property.attributes}
            
            # 1. Check attributes
            for attr_name, expected_value in filters.get('attributes', {}).items():
                if attr_name not in property_attrs:
                    return False
                if property_attrs[attr_name] != expected_value:
                    return False
            
            # 2. Check must_have attributes
            for attr_name in filters.get('must_have', []):
                if attr_name not in property_attrs:
                    return False
            
            # 3. Check must_not_have attributes
            for item in filters.get('must_not_have', []):
                attr_name = item['attribute']
                attr_value = item['value']
                
                if attr_name in property_attrs:
                    if attr_value is None or property_attrs[attr_name] == attr_value:
                        return False
            
            # 4. Check property type
            if filters.get('property_type'):
                prop_type = filters['property_type'].lower()
                if prop_type not in property.name.lower():
                    return False
            
            # 5. Check location
            if filters.get('location'):
                loc = filters['location'].lower()
                if loc not in property.location.lower():
                    return False
            
            return True
            
        except:
            return False
    
    def _is_partial_match(self, property, filters: Dict, query: str) -> bool:
        """Cek apakah properti partial match dengan beberapa kriteria"""
        try:
            query_lower = query.lower()
            property_attrs = {a.attribute_type.name: a.value for a in property.attributes}
            
            # SPECIAL CASE: "apartemen tidak berisik"
            if 'apartemen' in query_lower and 'tidak berisik' in query_lower:
                # Untuk kasus ini, return semua apartemen
                return 'apartemen' in property.name.lower()
            
            # CASE 1: Check property type match
            if filters.get('property_type'):
                prop_type = filters['property_type'].lower()
                if prop_type in property.name.lower():
                    return True
            
            # CASE 2: Check at least one attribute match
            matched_attrs = 0
            total_attrs = len(filters.get('attributes', {}))
            
            for attr_name, expected_value in filters.get('attributes', {}).items():
                if attr_name in property_attrs:
                    if property_attrs[attr_name] == expected_value:
                        matched_attrs += 1
            
            # Jika match minimal 1 atribut dari yang diminta
            if total_attrs > 0 and matched_attrs > 0:
                return True
            
            # CASE 3: Check location match
            if filters.get('location'):
                loc = filters['location'].lower()
                if loc in property.location.lower():
                    return True
            
            # CASE 4: Check text in name or description
            search_text = f"{property.name} {property.description}".lower()
            if filters.get('text_search'):
                for word in filters['text_search'].split():
                    if len(word) > 3 and word in search_text:
                        return True
            
            return False
            
        except:
            return False
    
    def _calculate_match_score(self, property, parsed: Dict, query: str) -> Tuple[int, str]:
        """Hitung score match dan tentukan tipe match"""
        try:
            query_lower = query.lower()
            filters = parsed['filters']
            property_attrs = {a.attribute_type.name: a.value for a in property.attributes}
            
            score = 0
            
            # 1. Check exact attributes match
            exact_attrs = 0
            for attr_name, expected_value in filters.get('attributes', {}).items():
                if attr_name in property_attrs and property_attrs[attr_name] == expected_value:
                    exact_attrs += 1
                    score += 30
            
            # 2. Check property type match
            if filters.get('property_type'):
                prop_type = filters['property_type'].lower()
                if prop_type in property.name.lower():
                    score += 20
            
            # 3. Check location match
            if filters.get('location'):
                loc = filters['location'].lower()
                if loc in property.location.lower():
                    score += 15
            
            # 4. Check text match
            search_text = f"{property.name} {property.location} {property.description}".lower()
            if filters.get('text_search'):
                for word in filters['text_search'].split():
                    if len(word) > 3 and word in search_text:
                        score += 5
            
            # SPECIAL CASE: "apartemen tidak berisik"
            if 'apartemen' in query_lower and 'tidak berisik' in query_lower:
                if 'apartemen' in property.name.lower():
                    score += 25  # Bonus untuk apartemen
                    # Extra bonus jika suara=tenang
                    if 'suara' in property_attrs and property_attrs['suara'] == 'tenang':
                        score += 50
            
            # Tentukan match type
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
        """Dapatkan alasan match untuk display"""
        reasons = []
        
        try:
            query_lower = query.lower()
            property_attrs = {a.attribute_type.name: a.value for a in property.attributes}
            filters = parsed['filters']
            
            # Check property type
            if filters.get('property_type'):
                prop_type = filters['property_type'].lower()
                if prop_type in property.name.lower():
                    reasons.append(f"Tipe: {prop_type}")
            
            # Check attributes
            for attr_name, expected_value in filters.get('attributes', {}).items():
                if attr_name in property_attrs:
                    if property_attrs[attr_name] == expected_value:
                        reasons.append(f"{attr_name}: {expected_value}")
                    elif 'apartemen' in query_lower and 'tidak berisik' in query_lower and attr_name == 'suara':
                        # Untuk kasus khusus, tetap beri tahu nilai sebenarnya
                        reasons.append(f"{attr_name}: {property_attrs[attr_name]}")
            
            # Check location
            if filters.get('location'):
                loc = filters['location'].lower()
                if loc in property.location.lower():
                    reasons.append(f"Lokasi: {loc}")
            
            # Jika tidak ada reasons, beri alasan umum
            if not reasons:
                if 'apartemen' in query_lower and 'apartemen' in property.name.lower():
                    reasons.append("Apartemen tersedia")
                else:
                    reasons.append("Properti tersedia")
            
        except:
            reasons = ["Properti tersedia"]
        
        return reasons[:3]
    
    def _get_random_sample(self, properties: List, count: int = 5) -> List:
        """Dapatkan sampel acak dari properti"""
        try:
            if len(properties) <= count:
                return list(properties)
            return random.sample(properties, count)
        except:
            return properties[:count]
    
    def _get_random_recommendations(self, query: str, start_time) -> Dict:
        """Beri rekomendasi acak untuk query kosong"""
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
    
    def _log_search(self, query: str, result_count: int):
        """Log pencarian ke database"""
        try:
            search_log = SearchHistory(
                query=query[:500],
                result_count=result_count
            )
            db.session.add(search_log)
            db.session.commit()
            
            # Update cache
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
            
            # Saran berdasarkan atribut
            for attr_name, attr_type in self.attribute_types.items():
                if partial_lower in attr_type.display_name.lower():
                    suggestions.append(f"{attr_type.display_name} ...")
            
            # Saran berdasarkan lokasi
            locations = ['Makassar', 'Panakkukang', 'BTP', 'Mariso', 'Tamalate', 'Rappocini']
            for loc in locations:
                if partial_lower in loc.lower():
                    suggestions.append(f"di {loc}")
            
            # Saran umum
            common_searches = [
                "rumah tidak banjir",
                "apartemen murah",
                "rumah lingkungan bersih",
                "rumah aman dan bersih",
                "properti bebas banjir",
                "apartemen tenang"
            ]
            
            for search in common_searches:
                if partial_lower in search:
                    suggestions.append(search)
            
            # Hapus duplikat
            return list(dict.fromkeys(suggestions))[:8]
            
        except:
            return []