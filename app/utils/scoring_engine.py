"""
INTELLIGENT SCORING ENGINE FOR TECHNICAL PROPERTY ATTRIBUTES
Author: AI Property Search System
Version: 2.0
"""

import math
from typing import Dict, List, Tuple, Optional, Set
from datetime import datetime
import json


class IntelligentScoringEngine:
    """Engine scoring cerdas dengan support untuk atribut teknis properti"""
    
    def __init__(self):
        # Bobot untuk setiap dimensi scoring (dapat disesuaikan)
        self.weights = {
            # Core attributes (prioritas tinggi)
            'attribute_exact': 35,      # Exact attribute match
            'attribute_semantic': 25,   # Semantic attribute match
            'property_type': 15,        # Property type match
            'location': 15,             # Location match
            'price_proximity': 10,      # Price proximity
            'text_relevance': 8,        # Text relevance
            'completeness': 12,         # Bonus untuk complete matches
        }
        
        # Hierarki nilai untuk atribut yang memiliki gradasi kualitas
        self.value_hierarchies = {
            'tipe_rumah': {
                'values': ['36/72', '45/90', '54/120', '60/120'],
                'weights': [0.25, 0.5, 0.75, 1.0]  # Semakin besar = semakin baik
            },
            'pondasi': {
                'values': ['batu gunung', 'batu kali', 'fondasi beton'],
                'weights': [0.3, 0.6, 1.0]
            },
            'material_lantai': {
                'values': ['ubin', 'keramik', 'parket', 'marmer'],
                'weights': [0.25, 0.5, 0.75, 1.0]
            },
            'dinding': {
                'values': ['batako', 'bata merah', 'bata ringan'],
                'weights': [0.3, 0.6, 1.0]
            },
            'rangka_atap': {
                'values': ['kayu', 'baja ringan'],
                'weights': [0.4, 1.0]
            },
            'penutup_atap': {
                'values': ['genteng tanah', 'spandek', 'metal', 'genteng beton'],
                'weights': [0.25, 0.5, 0.75, 1.0]
            },
            'plafon': {
                'values': ['eternit', 'PVC', 'gypsum'],
                'weights': [0.3, 0.6, 1.0]
            },
            'listrik': {
                'values': ['PLN 900 W', 'PLN 1300 W', 'PLN 2200 W'],
                'weights': [0.3, 0.6, 1.0]
            },
            'kondisi_jalan': {
                'values': ['sirtu', 'aspal', 'beton'],
                'weights': [0.3, 0.6, 1.0]
            },
            'sumber_air': {
                'values': ['sumur got', 'sumur', 'sumur bor', 'PDAM'],
                'weights': [0.2, 0.4, 0.7, 1.0]
            },
            'sanitair': {
                'values': ['kloset jongkok', 'separet', 'kloset duduk'],
                'weights': [0.3, 0.6, 1.0]
            }
        }
        
        # Semantic similarity mappings untuk atribut teknis
        self.semantic_similarity = {
            'material_lantai': {
                'keramik': ['keramik', 'tegel', 'lantai keramik', 'granit kecil'],
                'marmer': ['marmer', 'granit', 'lantai marmer', 'batu alam'],
                'parket': ['parket', 'kayu', 'lantai kayu', 'wood'],
                'ubin': ['ubin', 'lantai ubin', 'tegel kuno']
            },
            'dinding': {
                'bata ringan': ['hebel', 'bata ringan', 'bata putih', 'dinding ringan'],
                'bata merah': ['bata merah', 'bata konvensional', 'bata tradisional'],
                'batako': ['batako', 'blok semen', 'dinding batako']
            },
            'pondasi': {
                'fondasi beton': ['fondasi beton', 'beton bertulang', 'pondasi kuat', 'cakar ayam'],
                'batu kali': ['batu kali', 'pondasi batu', 'batu kali'],
                'batu gunung': ['batu gunung', 'pondasi tradisional', 'batu alam']
            },
            'listrik': {
                'PLN 2200 W': ['listrik besar', '2200 watt', 'daya besar', 'listrik kuat'],
                'PLN 1300 W': ['listrik sedang', '1300 watt', 'daya sedang'],
                'PLN 900 W': ['listrik kecil', '900 watt', 'daya standar', 'listrik dasar']
            },
            'sumber_air': {
                'PDAM': ['air pdam', 'air ledeng', 'air kota', 'air bersih'],
                'sumur bor': ['sumur bor', 'air dalam', 'sumur artesis'],
                'sumur': ['sumur', 'air sumur', 'sumur tradisional'],
                'sumur got': ['sumur got', 'air dangkal', 'sumur biasa']
            }
        }
        
        # Property type mappings
        self.property_types = {
            'rumah': ['house', 'home', 'hunian', 'tempat tinggal', 'residence'],
            'apartemen': ['apartment', 'apt', 'flat', 'unit', 'studio'],
            'townhouse': ['townhouse', 'cluster', 'rumah susun'],
            'ruko': ['ruko', 'rumah toko', 'shop house']
        }
        
        # Developer reputation scores
        self.developer_reputation = {
            'PT. Elite Developer': 10,
            'PT. Permata Nusantara': 9,
            'PT. Cahaya Properti': 8,
            'PT. Anugrah Pratama Gowa': 7,
            'PT. Bukit Sejahtera': 7,
            'PT. Mawar Properti': 6,
            'PT. Cendana Properti': 6,
            'PT. Studio Properti': 5
        }
    
    def calculate_property_score(self, property, parsed_query: Dict, 
                               original_query: str, context: Dict = None) -> Tuple[int, str, Dict]:
        """
        Hitung skor properti dengan multi-dimensional scoring
        Returns: (score 0-100, match_type, scoring_breakdown)
        """
        scoring_breakdown = {
            'dimensions': {},
            'matches': [],
            'bonuses': [],
            'penalties': []
        }
        
        total_score = 0
        max_possible = 0
        
        # 1. ATTRIBUTE MATCHING (Exact + Hierarchical)
        attr_score, attr_details = self._calculate_attribute_score(property, parsed_query['filters'])
        total_score += attr_score * (self.weights['attribute_exact'] / 100)
        max_possible += self.weights['attribute_exact']
        
        scoring_breakdown['dimensions']['attributes'] = {
            'score': attr_score,
            'details': attr_details,
            'weight': self.weights['attribute_exact']
        }
        
        # 2. SEMANTIC ATTRIBUTE MATCHING
        semantic_score, semantic_details = self._calculate_semantic_score(property, parsed_query, original_query)
        total_score += semantic_score * (self.weights['attribute_semantic'] / 100)
        max_possible += self.weights['attribute_semantic']
        
        scoring_breakdown['dimensions']['semantic'] = {
            'score': semantic_score,
            'details': semantic_details,
            'weight': self.weights['attribute_semantic']
        }
        
        # 3. PROPERTY TYPE MATCHING
        type_score, type_details = self._calculate_property_type_score(property, parsed_query, original_query)
        total_score += type_score * (self.weights['property_type'] / 100)
        max_possible += self.weights['property_type']
        
        scoring_breakdown['dimensions']['property_type'] = {
            'score': type_score,
            'details': type_details,
            'weight': self.weights['property_type']
        }
        
        # 4. LOCATION MATCHING
        location_score, location_details = self._calculate_location_score(property, parsed_query)
        total_score += location_score * (self.weights['location'] / 100)
        max_possible += self.weights['location']
        
        scoring_breakdown['dimensions']['location'] = {
            'score': location_score,
            'details': location_details,
            'weight': self.weights['location']
        }
        
        # 5. PRICE PROXIMITY
        price_score, price_details = self._calculate_price_score(property, parsed_query)
        total_score += price_score * (self.weights['price_proximity'] / 100)
        max_possible += self.weights['price_proximity']
        
        scoring_breakdown['dimensions']['price'] = {
            'score': price_score,
            'details': price_details,
            'weight': self.weights['price_proximity']
        }
        
        # 6. TEXT RELEVANCE
        text_score, text_details = self._calculate_text_score(property, original_query)
        total_score += text_score * (self.weights['text_relevance'] / 100)
        max_possible += self.weights['text_relevance']
        
        scoring_breakdown['dimensions']['text'] = {
            'score': text_score,
            'details': text_details,
            'weight': self.weights['text_relevance']
        }
        
        # 7. COMPLETENESS BONUS (Bonus jika banyak atribut yang cocok)
        completeness_bonus = self._calculate_completeness_bonus(property, parsed_query['filters'])
        total_score += completeness_bonus * (self.weights['completeness'] / 100)
        
        if completeness_bonus > 0:
            scoring_breakdown['bonuses'].append({
                'type': 'completeness',
                'score': completeness_bonus,
                'reason': f'Match {len(attr_details.get("exact_matches", []))} atribut'
            })
        
        # 8. DEVELOPER REPUTATION BONUS
        dev_bonus = self._calculate_developer_bonus(property)
        total_score += dev_bonus
        
        if dev_bonus > 0:
            scoring_breakdown['bonuses'].append({
                'type': 'developer_reputation',
                'score': dev_bonus,
                'reason': 'Developer ternama'
            })
        
        # 9. PROGRESSIVE BONUS (semakin banyak match, bonus semakin besar)
        progressive_bonus = self._calculate_progressive_bonus(scoring_breakdown)
        total_score += progressive_bonus
        
        if progressive_bonus > 0:
            scoring_breakdown['bonuses'].append({
                'type': 'progressive',
                'score': progressive_bonus,
                'reason': 'Multiple dimension matches'
            })
        
        # 10. APPLY PENALTIES
        penalties = self._calculate_penalties(property, parsed_query)
        total_score = max(0, total_score - penalties)
        
        if penalties > 0:
            scoring_breakdown['penalties'].append({
                'type': 'mismatch',
                'score': -penalties,
                'reason': 'Attribute mismatch penalties'
            })
        
        # Normalize to 0-100 scale
        if max_possible > 0:
            normalized_score = (total_score / max_possible) * 100
        else:
            normalized_score = 0
        
        # Determine match type
        match_type = self._determine_match_type(normalized_score, scoring_breakdown)
        
        # Add overall match reasons
        scoring_breakdown['match_reasons'] = self._extract_match_reasons(scoring_breakdown)
        
        return min(100, int(normalized_score)), match_type, scoring_breakdown
    
    def _calculate_attribute_score(self, property, filters: Dict) -> Tuple[int, Dict]:
        """Hitung skor untuk exact dan hierarchical attribute matches"""
        property_attrs = {a.attribute_type.name: a.value for a in property.attributes}
        requested_attrs = filters.get('attributes', {})
        
        if not requested_attrs:
            return 0, {'exact_matches': [], 'hierarchical_matches': [], 'total_score': 0, 'max_score': 35}
        
        exact_matches = []
        hierarchical_matches = []
        total_score = 0
        max_score = 35
        
        for attr_name, requested_value in requested_attrs.items():
            if attr_name in property_attrs:
                property_value = property_attrs[attr_name]
                
                # 1. Exact match (prioritas tertinggi)
                if property_value == requested_value:
                    exact_matches.append({
                        'attribute': attr_name,
                        'value': property_value,
                        'match_level': 'exact',
                        'score': 10  # 10 poin per exact match
                    })
                    total_score += 10
                
                # 2. Hierarchical match (jika ada dalam hierarchy)
                elif attr_name in self.value_hierarchies:
                    hierarchy = self.value_hierarchies[attr_name]
                    
                    if requested_value in hierarchy['values'] and property_value in hierarchy['values']:
                        req_idx = hierarchy['values'].index(requested_value)
                        prop_idx = hierarchy['values'].index(property_value)
                        
                        # Hitung similarity berdasarkan posisi hierarki
                        req_weight = hierarchy['weights'][req_idx]
                        prop_weight = hierarchy['weights'][prop_idx]
                        
                        # Skor berdasarkan kedekatan hierarki
                        similarity = 1.0 - abs(req_weight - prop_weight)
                        
                        if similarity >= 0.5:  # Minimal 50% similar
                            match_score = similarity * 8  # Maks 8 poin untuk hierarchical match
                            hierarchical_matches.append({
                                'attribute': attr_name,
                                'requested': requested_value,
                                'actual': property_value,
                                'match_level': 'hierarchical',
                                'similarity': similarity,
                                'score': match_score
                            })
                            total_score += match_score
        
        # Cap the score
        total_score = min(total_score, max_score)
        
        return int(total_score), {
            'exact_matches': exact_matches,
            'hierarchical_matches': hierarchical_matches,
            'total_score': total_score,
            'max_score': max_score
        }
    
    def _calculate_semantic_score(self, property, parsed_query: Dict, query: str) -> Tuple[int, Dict]:
        """Hitung skor untuk semantic matches (makna, bukan nilai exact)"""
        property_attrs = {a.attribute_type.name: a.value for a in property.attributes}
        query_lower = query.lower()
        
        semantic_matches = []
        total_score = 0
        max_score = 25
        
        # Check for semantic keywords in query
        for attr_name, attr_value in property_attrs.items():
            if attr_name in self.semantic_similarity:
                semantic_group = self.semantic_similarity[attr_name]
                
                if attr_value in semantic_group:
                    synonyms = semantic_group[attr_value]
                    
                    # Check if any synonym appears in query
                    for synonym in synonyms:
                        if synonym in query_lower:
                            semantic_matches.append({
                                'attribute': attr_name,
                                'value': attr_value,
                                'synonym': synonym,
                                'match_level': 'semantic',
                                'score': 7  # 7 poin per semantic match
                            })
                            total_score += 7
                            break
        
        # Check for technical terms in property description and name
        search_text = f"{property.name} {property.description}".lower()
        
        # List of technical keywords to look for
        technical_keywords = [
            'baja ringan', 'hebel', 'marmer', 'granit', 'parket',
            'fondasi beton', 'cakar ayam', 'plafon gypsum',
            'kloset duduk', 'air pdam', 'listrik 2200'
        ]
        
        for keyword in technical_keywords:
            if keyword in query_lower and keyword in search_text:
                semantic_matches.append({
                    'attribute': 'technical',
                    'keyword': keyword,
                    'match_level': 'semantic',
                    'score': 5
                })
                total_score += 5
        
        total_score = min(total_score, max_score)
        
        return int(total_score), {
            'semantic_matches': semantic_matches,
            'total_score': total_score,
            'max_score': max_score
        }
    
    def _calculate_property_type_score(self, property, parsed_query: Dict, query: str) -> Tuple[int, Dict]:
        """Hitung skor untuk kecocokan tipe properti"""
        query_lower = query.lower()
        property_name_lower = property.name.lower()
        
        # Check if specific property type is requested in filters
        requested_type = parsed_query['filters'].get('property_type')
        
        if requested_type:
            # Exact type match from filters
            if requested_type.lower() in property_name_lower:
                return 15, {'match': 'exact', 'type': requested_type}
        
        # Check for property type keywords in query
        for prop_type, synonyms in self.property_types.items():
            # Check if type or its synonyms appear in query
            type_keywords = [prop_type] + synonyms
            
            for keyword in type_keywords:
                if keyword in query_lower:
                    # Check if property matches this type
                    if prop_type in property_name_lower:
                        return 10, {'match': 'semantic', 'type': prop_type, 'keyword': keyword}
        
        # Check for cluster/residence patterns
        if 'cluster' in query_lower and 'cluster' in property_name_lower:
            return 8, {'match': 'cluster', 'reason': 'Cluster property'}
        
        if 'residence' in query_lower and 'residence' in property_name_lower:
            return 8, {'match': 'residence', 'reason': 'Residence property'}
        
        return 0, {'match': 'none'}
    
    def _calculate_location_score(self, property, parsed_query: Dict) -> Tuple[int, Dict]:
        """Hitung skor untuk kecocokan lokasi"""
        requested_location = parsed_query['filters'].get('location')
        property_location = property.location.lower()
        
        if not requested_location:
            return 0, {'match': 'none'}
        
        # Exact location match
        if requested_location.lower() in property_location:
            return 15, {'match': 'exact', 'location': requested_location}
        
        # Partial location match
        location_mappings = {
            'makassar': ['makasar', 'mks', 'kota makassar'],
            'gowa': ['kabupaten gowa', 'sungguminasa'],
            'panakkukang': ['panakukang', 'pnk'],
            'tallo': ['tallo', 'utara makassar'],
            'biringkanaya': ['biringkanaya', 'timur makassar'],
            'jenetallasa': ['jenetallasa', 'jl residence'],
            'bontomarannu': ['bontomarannu', 'gowa utara'],
            'sudirman': ['sudirman', 'pusat makassar']
        }
        
        for loc, keywords in location_mappings.items():
            if requested_location.lower() == loc:
                # Check if any related keyword appears in property location
                for keyword in keywords:
                    if keyword in property_location:
                        return 10, {
                            'match': 'partial', 
                            'requested': requested_location,
                            'found': keyword
                        }
        
        return 0, {'match': 'none'}
    
    def _calculate_price_score(self, property, parsed_query: Dict) -> Tuple[int, Dict]:
        """Hitung skor untuk kedekatan harga"""
        price_filter = parsed_query['filters'].get('price')
        
        if not price_filter or not property.price:
            return 0, {'match': 'none'}
        
        target_price = price_filter.get('value')
        operator = price_filter.get('operator', '≈')
        
        if not target_price:
            return 0, {'match': 'none'}
        
        # Calculate price ratio (how close the price is to target)
        if target_price > 0:
            price_ratio = min(property.price, target_price) / max(property.price, target_price)
        else:
            return 0, {'match': 'none'}
        
        # Different scoring based on operator
        if operator == '=' or operator == '≈':
            # Exact or approximate match
            if operator == '≈':
                # For approximate, accept within 25%
                margin = target_price * 0.25
                if abs(property.price - target_price) <= margin:
                    score = int(price_ratio * 10)  # Up to 10 points
                    return score, {
                        'match': 'approximate',
                        'ratio': price_ratio,
                        'operator': operator
                    }
            else:
                # Exact match (rare)
                if property.price == target_price:
                    return 10, {'match': 'exact', 'operator': operator}
        
        elif operator == '<=' or operator == '<':
            # Maximum price
            if property.price <= target_price:
                # Bonus for being well under the max
                if property.price <= target_price * 0.75:
                    return 10, {'match': 'under_max', 'ratio': price_ratio}
                else:
                    return 7, {'match': 'at_max', 'ratio': price_ratio}
        
        elif operator == '>=' or operator == '>':
            # Minimum price
            if property.price >= target_price:
                # Bonus for being well over the min
                if property.price >= target_price * 1.25:
                    return 10, {'match': 'over_min', 'ratio': price_ratio}
                else:
                    return 7, {'match': 'at_min', 'ratio': price_ratio}
        
        return 0, {'match': 'none'}
    
    def _calculate_text_score(self, property, query: str) -> Tuple[int, Dict]:
        """Hitung skor untuk relevansi teks"""
        search_text = f"{property.name} {property.location} {property.description}".lower()
        query_lower = query.lower()
        
        # Remove stopwords
        stopwords = {'yang', 'di', 'dan', 'untuk', 'dengan', 'pada', 'ke', 'dari', 'apa', 'yang', 'nya'}
        query_tokens = [word for word in query_lower.split() if word not in stopwords and len(word) > 2]
        
        matches = []
        total_score = 0
        
        for token in query_tokens:
            if token in search_text:
                matches.append(token)
                total_score += 2  # 2 points per matching word
        
        # Bonus for exact phrase matches
        if len(query_tokens) >= 2:
            # Check for consecutive word matches
            for i in range(len(query_tokens) - 1):
                phrase = f"{query_tokens[i]} {query_tokens[i+1]}"
                if phrase in search_text:
                    total_score += 3  # Bonus for phrase match
        
        # Cap at 8 points
        total_score = min(total_score, 8)
        
        return total_score, {
            'matches': matches,
            'total_score': total_score,
            'max_score': 8
        }
    
    def _calculate_completeness_bonus(self, property, filters: Dict) -> int:
        """Bonus jika banyak atribut yang cocok (completeness)"""
        property_attrs = {a.attribute_type.name: a.value for a in property.attributes}
        requested_attrs = filters.get('attributes', {})
        
        if not requested_attrs:
            return 0
        
        # Count matches
        matches = 0
        for attr_name, requested_value in requested_attrs.items():
            if attr_name in property_attrs:
                property_value = property_attrs[attr_name]
                
                # Exact match
                if property_value == requested_value:
                    matches += 1
                # Hierarchical match (count as partial)
                elif attr_name in self.value_hierarchies:
                    hierarchy = self.value_hierarchies[attr_name]
                    if requested_value in hierarchy['values'] and property_value in hierarchy['values']:
                        req_idx = hierarchy['values'].index(requested_value)
                        prop_idx = hierarchy['values'].index(property_value)
                        if abs(req_idx - prop_idx) <= 1:  # Adjacent in hierarchy
                            matches += 0.5
        
        # Calculate match ratio
        match_ratio = matches / len(requested_attrs) if requested_attrs else 0
        
        # Progressive bonus
        if match_ratio >= 1.0:
            return 12  # All attributes match perfectly
        elif match_ratio >= 0.75:
            return 9   # 75% match
        elif match_ratio >= 0.5:
            return 6   # 50% match
        elif match_ratio >= 0.25:
            return 3   # 25% match
        
        return 0
    
    def _calculate_developer_bonus(self, property) -> int:
        """Bonus berdasarkan reputasi developer"""
        property_attrs = {a.attribute_type.name: a.value for a in property.attributes}
        
        developer = property_attrs.get('nama_developer', '')
        if developer in self.developer_reputation:
            return self.developer_reputation[developer]
        
        return 0
    
    def _calculate_progressive_bonus(self, scoring_breakdown: Dict) -> int:
        """Bonus progresif untuk multiple dimension matches"""
        dimensions_with_score = 0
        
        for dim_name, dim_data in scoring_breakdown.get('dimensions', {}).items():
            if dim_data.get('score', 0) > 0:
                dimensions_with_score += 1
        
        # Bonus berdasarkan jumlah dimensi yang match
        if dimensions_with_score >= 5:
            return 8
        elif dimensions_with_score >= 4:
            return 5
        elif dimensions_with_score >= 3:
            return 3
        
        return 0
    
    def _calculate_penalties(self, property, parsed_query: Dict) -> int:
        """Penalti untuk mismatches atau hal yang tidak diinginkan"""
        penalties = 0
        property_attrs = {a.attribute_type.name: a.value for a in property.attributes}
        
        # Check for "must not have" attributes
        for attr_name in parsed_query['filters'].get('must_not_have', []):
            if attr_name in property_attrs:
                penalties += 20  # Heavy penalty for forbidden attribute
        
        # Check for opposite values in hierarchies
        requested_attrs = parsed_query['filters'].get('attributes', {})
        
        for attr_name, requested_value in requested_attrs.items():
            if attr_name in property_attrs:
                property_value = property_attrs[attr_name]
                
                # Check if values are opposite ends of hierarchy
                if attr_name in self.value_hierarchies:
                    hierarchy = self.value_hierarchies[attr_name]
                    
                    if requested_value in hierarchy['values'] and property_value in hierarchy['values']:
                        req_idx = hierarchy['values'].index(requested_value)
                        prop_idx = hierarchy['values'].index(property_value)
                        
                        # Penalize if opposite ends of spectrum
                        if abs(req_idx - prop_idx) >= 2:  # e.g., "mewah" vs "sederhana"
                            penalties += 15
        
        return penalties
    
    def _determine_match_type(self, score: int, scoring_breakdown: Dict) -> str:
        """Tentukan tipe match berdasarkan skor dan breakdown"""
        # Count exact attribute matches
        exact_matches = 0
        attr_data = scoring_breakdown['dimensions'].get('attributes', {})
        if 'details' in attr_data:
            exact_matches = len(attr_data['details'].get('exact_matches', []))
        
        # Determine match type
        if score >= 85:
            return 'excellent'
        elif score >= 70:
            return 'very_good'
        elif score >= 50:
            return 'good'
        elif score >= 30:
            return 'partial'
        elif score >= 10:
            return 'weak'
        else:
            return 'recommended'
    
    def _extract_match_reasons(self, scoring_breakdown: Dict) -> List[str]:
        """Extract alasan match untuk ditampilkan ke user"""
        reasons = []
        
        # 1. Attribute matches
        attr_data = scoring_breakdown['dimensions'].get('attributes', {})
        if attr_data.get('score', 0) > 0:
            details = attr_data.get('details', {})
            
            for match in details.get('exact_matches', []):
                reasons.append(f"{match['attribute']}: {match['value']}")
            
            for match in details.get('hierarchical_matches', []):
                reasons.append(f"{match['attribute']}: {match['actual']} (mendekati {match['requested']})")
        
        # 2. Semantic matches
        semantic_data = scoring_breakdown['dimensions'].get('semantic', {})
        if semantic_data.get('score', 0) > 0:
            details = semantic_data.get('details', {})
            
            for match in details.get('semantic_matches', []):
                if match['attribute'] != 'technical':
                    reasons.append(f"{match['attribute']}: {match['value']}")
        
        # 3. Location match
        loc_data = scoring_breakdown['dimensions'].get('location', {})
        if loc_data.get('score', 0) > 0:
            details = loc_data.get('details', {})
            if details.get('match') != 'none':
                reasons.append(f"Lokasi: {details.get('location', details.get('found', 'sesuai'))}")
        
        # 4. Property type match
        type_data = scoring_breakdown['dimensions'].get('property_type', {})
        if type_data.get('score', 0) > 0:
            details = type_data.get('details', {})
            if details.get('match') != 'none':
                reasons.append(f"Tipe properti: {details.get('type', 'sesuai')}")
        
        # 5. Price match
        price_data = scoring_breakdown['dimensions'].get('price', {})
        if price_data.get('score', 0) > 0:
            details = price_data.get('details', {})
            if details.get('match') != 'none':
                reasons.append("Harga sesuai")
        
        # 6. Add bonuses reasons
        for bonus in scoring_breakdown.get('bonuses', []):
            if bonus['type'] == 'completeness':
                reasons.append("Banyak kriteria cocok")
            elif bonus['type'] == 'developer_reputation':
                reasons.append("Developer ternama")
            elif bonus['type'] == 'progressive':
                reasons.append("Multiple kriteria terpenuhi")
        
        # Limit to top reasons and ensure uniqueness
        unique_reasons = []
        seen = set()
        for reason in reasons:
            if reason not in seen:
                unique_reasons.append(reason)
                seen.add(reason)
        
        return unique_reasons[:5]