# app/utils/search_engine.py - PATTERN-BASED VERSION
import re
import json
import random
import hashlib
from datetime import datetime, timedelta
import Levenshtein
from typing import Dict, List, Tuple, Optional, Callable
from app.models import db, Property, AttributeType, PropertyAttribute, SearchHistory,ClickHistory, SearchPattern, LearnedSynonym, PropertyPopularity
from .scoring_engine import IntelligentScoringEngine

# app/utils/search_engine.py - VERSION WITH LEARNING
class SmartSearchEngine:
    def __init__(self):
        self.threshold = 85
        self.pattern_handlers = []
        self.semantic_mappings = {}
        self.search_history = []
        self.session_id = self._generate_session_id()
        
        # Tambah scoring engine
        self.scoring_engine = IntelligentScoringEngine()
        
        # Learning parameters
        self.click_weight = 0.3
        self.ctr_weight = 0.2
        self.min_confidence = 0.3
        
        self._load_data()
        self._register_pattern_handlers()
    
    def _generate_session_id(self):
        """Generate session ID untuk tracking tanpa login"""
        import uuid
        return str(uuid.uuid4())[:8]
    
    def _load_data(self):
        """Load semua data yang diperlukan untuk pencarian"""
        try:
            self.attribute_types = {at.name: at for at in AttributeType.query.all()}
            self._load_default_synonyms()
            self._load_learned_synonyms()  # Load learned synonyms dari database
            self._load_semantic_mappings()
            self._load_search_history()
            self._load_popular_patterns()  # Load pola pencarian yang sering digunakan
        except Exception as e:
            print(f"Error loading data: {e}")
            self.attribute_types = {}
            self.default_synonyms = {}
            self.learned_synonyms = {}
            self.semantic_mappings = {}
            self.search_history = []
            self.popular_patterns = []
    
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
    
    def _load_learned_synonyms(self):
        """Load sinonim yang sudah dipelajari dari database"""
        self.learned_synonyms = {}
        try:
            synonyms = LearnedSynonym.query.filter(
                LearnedSynonym.confidence >= self.min_confidence
            ).all()
            
            for syn in synonyms:
                if syn.original_word not in self.learned_synonyms:
                    self.learned_synonyms[syn.original_word] = []
                
                # Tambahkan dengan confidence sebagai weight
                self.learned_synonyms[syn.original_word].append({
                    'word': syn.synonym_word,
                    'confidence': syn.confidence,
                    'source': syn.source,
                    'usage_count': syn.usage_count
                })
            
            print(f"Loaded {len(self.learned_synonyms)} learned synonym groups")
        except Exception as e:
            print(f"Error loading learned synonyms: {e}")
            self.learned_synonyms = {}
    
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
            ).limit(100).all()
            self.search_history = [{
                'query': sh.query,
                'results': sh.result_count,
                'time': sh.searched_at
            } for sh in recent_searches if sh.query]
        except:
            self.search_history = []
    
    def _load_popular_patterns(self):
        """Load pola pencarian yang populer dari database"""
        self.popular_patterns = []
        try:
            patterns = SearchPattern.query.order_by(
                SearchPattern.usage_count.desc()
            ).limit(20).all()
            
            for pattern in patterns:
                self.popular_patterns.append({
                    'pattern_key': pattern.pattern_key,
                    'usage_count': pattern.usage_count,
                    'clicked_properties': pattern.get_clicked_properties(),
                    'click_counts': pattern.get_click_counts()
                })
            
            print(f"Loaded {len(self.popular_patterns)} popular patterns")
        except Exception as e:
            print(f"Error loading popular patterns: {e}")
            self.popular_patterns = []
    
    def _register_pattern_handlers(self):
        """Daftarkan semua pattern handler"""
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
        self.pattern_handlers.sort(key=lambda x: x['priority'], reverse=True)
    
    # ============================================
    # LEARNING METHODS - INTI SISTEM BELAJAR
    # ============================================
    
    def record_click(self, query: str, property_id: int):
        """Catat ketika user mengklik properti dari hasil search"""
        try:
            normalized_query = self.normalize_query(query)['normalized']
            
            # 1. Simpan ke ClickHistory
            click = ClickHistory(
                query=normalized_query[:500],
                property_id=property_id,
                session_id=self.session_id,
                clicked_at=datetime.utcnow()
            )
            db.session.add(click)
            
            # 2. Update SearchPattern
            pattern_key = self._extract_pattern_key(normalized_query)
            pattern = SearchPattern.query.filter_by(pattern_key=pattern_key).first()
            
            if not pattern:
                pattern = SearchPattern(
                    pattern_key=pattern_key,
                    original_queries=json.dumps([query[:200]]),
                    usage_count=0
                )
                db.session.add(pattern)
            else:
                # Update original queries list
                queries = pattern.get_original_queries()
                if query[:200] not in queries:
                    queries.append(query[:200])
                    pattern.original_queries = json.dumps(queries[:50])  # Keep last 50
            
            pattern.usage_count += 1
            pattern.last_used = datetime.utcnow()
            pattern.add_click(property_id)
            
            # 3. Update PropertyPopularity
            popularity = PropertyPopularity.query.filter_by(property_id=property_id).first()
            if not popularity:
                popularity = PropertyPopularity(
                    property_id=property_id,
                    total_clicks=1,
                    search_appearances=0,
                    click_through_rate=0.0
                )
                db.session.add(popularity)
            else:
                popularity.total_clicks += 1
                popularity.update_ctr()
                popularity.last_interaction = datetime.utcnow()
            
            # 4. Learn synonyms dari pola klik
            self._learn_from_click_pattern(query, normalized_query, property_id)
            
            db.session.commit()
            print(f"Recorded click: query='{normalized_query}', property={property_id}")
            
            # Reload data untuk memperbarui cache
            self._load_popular_patterns()
            self._load_learned_synonyms()
            
            return True
            
        except Exception as e:
            db.session.rollback()
            print(f"Error recording click: {e}")
            return False
    
    def record_search_appearance(self, property_id: int):
        """Catat ketika properti muncul di hasil pencarian"""
        try:
            popularity = PropertyPopularity.query.filter_by(property_id=property_id).first()
            if not popularity:
                popularity = PropertyPopularity(
                    property_id=property_id,
                    total_clicks=0,
                    search_appearances=1,
                    click_through_rate=0.0
                )
                db.session.add(popularity)
            else:
                popularity.search_appearances += 1
                popularity.update_ctr()
            
            db.session.commit()
            return True
        except:
            db.session.rollback()
            return False
    
    def _learn_from_click_pattern(self, original_query: str, normalized_query: str, property_id: int):
        """Belajar dari pola klik untuk extract sinonim baru"""
        try:
            # Dapatkan properti yang diklik
            property = Property.query.get(property_id)
            if not property:
                return
            
            # Dapatkan atribut properti
            property_attrs = {a.attribute_type.name: a.value for a in property.attributes}
            
            # Tokenize query
            query_tokens = set(normalized_query.split())
            
            # Untuk setiap atribut properti, coba cocokkan dengan kata dalam query
            for attr_name, attr_value in property_attrs.items():
                attr_display_name = self.attribute_types.get(attr_name, AttributeType()).display_name.lower()
                
                # Cari kata dalam query yang mungkin merujuk ke atribut ini
                for token in query_tokens:
                    if len(token) > 2:  # Abaikan kata pendek
                        # Jika token mirip dengan display name atau value
                        similarity_to_name = Levenshtein.jaro_winkler(token, attr_display_name)
                        similarity_to_value = Levenshtein.jaro_winkler(token, attr_value.lower())
                        
                        if similarity_to_name > 0.8 or similarity_to_value > 0.8:
                            # Token mungkin adalah sinonim untuk attribute value
                            self._add_learned_synonym(
                                original_word=attr_value.lower(),
                                synonym_word=token,
                                confidence=min(similarity_to_name, similarity_to_value),
                                source='click_pattern'
                            )
            
            # Juga coba belajar dari nama properti
            property_name_lower = property.name.lower()
            for token in query_tokens:
                if len(token) > 3 and token in property_name_lower:
                    # Token ada dalam nama properti, mungkin merujuk ke tipe/lokasi
                    self._extract_potential_synonyms_from_property(property, token)
                    
        except Exception as e:
            print(f"Error in learn_from_click_pattern: {e}")
    
    def _add_learned_synonym(self, original_word: str, synonym_word: str, confidence: float, source: str):
        """Tambah sinonim yang dipelajari ke database"""
        try:
            # Jangan tambah jika sama atau confidence terlalu rendah
            if original_word == synonym_word or confidence < self.min_confidence:
                return
            
            # Cek apakah sinonim sudah ada
            existing = LearnedSynonym.query.filter_by(
                original_word=original_word,
                synonym_word=synonym_word
            ).first()
            
            if existing:
                # Update confidence dan usage count
                existing.confidence = max(existing.confidence, confidence)
                existing.usage_count += 1
            else:
                # Buat baru
                synonym = LearnedSynonym(
                    original_word=original_word,
                    synonym_word=synonym_word,
                    confidence=confidence,
                    source=source,
                    usage_count=1
                )
                db.session.add(synonym)
            
            db.session.commit()
            
        except Exception as e:
            db.session.rollback()
            print(f"Error adding learned synonym: {e}")
    
    def _extract_potential_synonyms_from_property(self, property, token: str):
        """Extract potensi sinonim dari properti"""
        try:
            # Cek jika token merujuk ke tipe properti
            property_types = ['rumah', 'apartemen', 'townhouse', 'villa', 'ruko']
            if token in property_types and token in property.name.lower():
                # Token adalah tipe properti
                for other_type in property_types:
                    if other_type != token:
                        self._add_learned_synonym(
                            original_word=token,
                            synonym_word=other_type,
                            confidence=0.6,
                            source='property_type'
                        )
            
            # Cek jika token merujuk ke lokasi
            locations = ['makassar', 'panakkukang', 'btp', 'mariso', 'rappocini', 'tamalate']
            if token in locations and token in property.location.lower():
                # Token adalah lokasi
                pass  # Untuk sekarang, skip lokasi synonyms
                
        except Exception as e:
            print(f"Error extracting synonyms from property: {e}")
    
    def _extract_pattern_key(self, normalized_query: str) -> str:
        """Extract pattern key dari query (untuk grouping similar queries)"""
        try:
            # Hapus stopwords dan kata umum
            stopwords = {'yang', 'di', 'dan', 'untuk', 'dengan', 'pada', 'ke', 'dari'}
            tokens = [token for token in normalized_query.split() if token not in stopwords]
            
            # Sort tokens untuk konsistensi
            tokens.sort()
            
            # Ambil 4 token pertama sebagai pattern key
            key_tokens = tokens[:4]
            
            if not key_tokens:
                return normalized_query[:100]
            
            return ' '.join(key_tokens)
        except:
            return normalized_query[:100]
    
    # ============================================
    # ENHANCED SEARCH WITH LEARNING
    # ============================================
    
    def search(self, query: str, limit: int = 50) -> Dict:
        """Search dengan intelligent scoring"""
        start_time = datetime.now()
        
        try:
            if not query or not query.strip():
                return self._get_learning_based_recommendations(query, start_time)
            
            parsed = self.parse_natural_language(query)
            
            # Tampilkan pattern name di debug
            if 'pattern_name' in parsed:
                print(f"Query '{query}' matched pattern: {parsed['pattern_name']}")
            
            all_properties = Property.query.all()
            
            if not all_properties:
                return self._create_empty_search_result(query, parsed, start_time, "Tidak ada properti dalam database")
            
            # DAPATKAN SEMUA PROPERTI YANG RELEVAN (tidak perlu grouping exact/partial)
            relevant_properties = []
            for prop in all_properties:
                if self._is_relevant(prop, parsed['filters'], query, parsed.get('pattern_name')):
                    relevant_properties.append(prop)
            
            # Jika tidak ada yang relevan, beri rekomendasi
            if not relevant_properties:
                recommended = self._get_learning_based_recommendations(query, start_time)
                return {
                    **recommended,
                    'parsed_query': parsed,
                    'message': 'Tidak ditemukan properti yang sesuai. Berikut rekomendasi:'
                }
            
            # HITUNG SCORE DENGAN INTELLIGENT SCORING
            scored_results = []
            for prop in relevant_properties[:limit]:  # Apply limit early for performance
                # Prepare context data untuk scoring
                context = self._get_scoring_context(prop.id, query)
                
                # Gunakan intelligent scoring engine
                score, match_type, scoring_details = self.scoring_engine.calculate_property_score(
                    property=prop,
                    parsed_query=parsed,
                    original_query=query,
                    context=context
                )
                
                # Tambah learning bonus
                learning_bonus = self._calculate_learning_bonus(prop.id, query, parsed)
                final_score = min(100, score + learning_bonus)
                
                # Catat appearance untuk CTR calculation
                self.record_search_appearance(prop.id)
                
                scored_results.append({
                    'property': prop,
                    'score': final_score,
                    'match_type': match_type,
                    'scoring_details': scoring_details,
                    'match_reasons': scoring_details.get('match_reasons', []),
                    'learning_bonus': learning_bonus
                })
            
            # Sort by score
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
                'message': f"Ditemukan {len(scored_results)} properti yang relevan"
            }
            
        except Exception as e:
            print(f"Search error: {e}")
            return self._create_error_result(query, e, start_time)
    
    def _is_relevant(self, property, filters: Dict, query: str, pattern_name: str = None) -> bool:
        """Cek apakah properti relevan dengan query (lebih longgar dari exact/partial)"""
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
            
            # Check attributes (minimal satu match)
            for attr_name, expected_value in filters.get('attributes', {}).items():
                if attr_name in property_attrs and property_attrs[attr_name] == expected_value:
                    return True
            
            # Check location
            if filters.get('location'):
                loc = filters['location'].lower()
                if loc in property.location.lower():
                    return True
            
            # Check text match (lebih longgar)
            search_text = f"{property.name} {property.description}".lower()
            query_words = query_lower.split()
            
            for word in query_words:
                if len(word) > 3 and word in search_text:
                    return True
            
            # Check for semantic matches in property description/name
            semantic_keywords = ['aman', 'bersih', 'tenang', 'bebas', 'bagus', 'baik']
            for keyword in semantic_keywords:
                if keyword in query_lower and keyword in search_text:
                    return True
            
            return False
            
        except:
            return False
    
    def _get_scoring_context(self, property_id: int, query: str) -> Dict:
        """Dapatkan context data untuk scoring"""
        context = {}
        
        try:
            # Get popularity data
            popularity = PropertyPopularity.query.filter_by(property_id=property_id).first()
            if popularity and popularity.search_appearances >= 3:
                context['popularity'] = popularity.click_through_rate
            
            # Get click history for this query pattern
            normalized_query = self.normalize_query(query)['normalized']
            pattern_key = self._extract_pattern_key(normalized_query)
            pattern = SearchPattern.query.filter_by(pattern_key=pattern_key).first()
            
            if pattern:
                click_counts = pattern.get_click_counts()
                clicks = click_counts.get(str(property_id), 0)
                context['query_clicks'] = clicks
        
        except Exception as e:
            print(f"Error getting scoring context: {e}")
        
        return context
      
    def _calculate_learning_bonus(self, property_id: int, query: str, parsed: Dict) -> int:
        """Hitung learning bonus untuk scoring"""
        bonus = 0
        
        try:
            # Click history bonus
            normalized_query = self.normalize_query(query)['normalized']
            pattern_key = self._extract_pattern_key(normalized_query)
            pattern = SearchPattern.query.filter_by(pattern_key=pattern_key).first()
            
            if pattern:
                click_counts = pattern.get_click_counts()
                clicks = click_counts.get(str(property_id), 0)
                bonus += min(clicks * 2, 10)  # Max 10 points for clicks
            
            # CTR bonus
            popularity = PropertyPopularity.query.filter_by(property_id=property_id).first()
            if popularity and popularity.search_appearances >= 5:
                ctr = popularity.click_through_rate
                if ctr > 0.3:
                    bonus += 8
                elif ctr > 0.2:
                    bonus += 5
                elif ctr > 0.1:
                    bonus += 3
        
        except:
            pass
        
        return bonus
    
    def _calculate_learning_enhanced_score(self, property, parsed: Dict, query: str) -> Tuple[int, str]:
        """Hitung score DENGAN faktor pembelajaran"""
        base_score, match_type = self._calculate_match_score(property, parsed, query)
        
        # LEARNING ENHANCEMENTS:
        learning_bonus = 0
        
        # 1. Click history bonus (properti yang sering diklik untuk query serupa)
        click_bonus = self._get_click_history_bonus(property.id, query)
        learning_bonus += click_bonus
        
        # 2. CTR bonus (properti dengan CTR tinggi)
        ctr_bonus = self._get_ctr_bonus(property.id)
        learning_bonus += ctr_bonus
        
        # 3. Pattern popularity bonus (properti yang sering muncul di pola pencarian serupa)
        pattern_bonus = self._get_pattern_bonus(property.id, query)
        learning_bonus += pattern_bonus
        
        # Apply learning bonus dengan weight
        total_score = base_score + (learning_bonus * self.click_weight)
        
        return min(int(total_score), 100), match_type
    
    def _get_click_history_bonus(self, property_id: int, query: str) -> float:
        """Bonus berdasarkan click history untuk query ini"""
        try:
            normalized_query = self.normalize_query(query)['normalized']
            pattern_key = self._extract_pattern_key(normalized_query)
            
            # Cari pattern di database
            pattern = SearchPattern.query.filter_by(pattern_key=pattern_key).first()
            if not pattern:
                return 0.0
            
            click_counts = pattern.get_click_counts()
            clicks_for_property = click_counts.get(str(property_id), 0)
            
            # Bonus: 2 poin per click, maksimal 20 poin
            return min(clicks_for_property * 2, 20)
            
        except:
            return 0.0
    
    def _get_ctr_bonus(self, property_id: int) -> float:
        """Bonus berdasarkan Click-Through Rate"""
        try:
            popularity = PropertyPopularity.query.filter_by(property_id=property_id).first()
            if not popularity or popularity.search_appearances < 5:
                return 0.0
            
            ctr = popularity.click_through_rate
            
            # Bonus berdasarkan CTR:
            # CTR > 30%: 15 poin
            # CTR > 20%: 10 poin  
            # CTR > 10%: 5 poin
            # Lainnya: 0 poin
            if ctr > 0.3:
                return 15.0
            elif ctr > 0.2:
                return 10.0
            elif ctr > 0.1:
                return 5.0
            else:
                return 0.0
                
        except:
            return 0.0
    
    def _get_pattern_bonus(self, property_id: int, query: str) -> float:
        """Bonus berdasarkan pola pencarian populer"""
        try:
            normalized_query = self.normalize_query(query)['normalized']
            total_bonus = 0.0
            
            for pattern_data in self.popular_patterns[:5]:  # Ambil 5 pattern terpopuler
                pattern_key = pattern_data['pattern_key']
                
                # Hitung similarity antara query dan pattern key
                similarity = Levenshtein.jaro_winkler(
                    normalized_query[:50],
                    pattern_key[:50]
                )
                
                if similarity > 0.7:  # Jika cukup similar
                    clicked_properties = pattern_data.get('clicked_properties', [])
                    click_counts = pattern_data.get('click_counts', {})
                    
                    if property_id in clicked_properties:
                        clicks = click_counts.get(str(property_id), 0)
                        # Bonus berdasarkan clicks di pattern serupa
                        pattern_bonus = min(clicks * 1.5, 15)
                        total_bonus += pattern_bonus * (similarity * 0.8)
            
            return min(total_bonus, 25)
            
        except:
            return 0.0
    
    def _get_learning_based_matches(self, query: str, parsed: Dict, all_properties: List) -> List:
        """Dapatkan rekomendasi berdasarkan pola pembelajaran"""
        try:
            normalized_query = self.normalize_query(query)['normalized']
            pattern_key = self._extract_pattern_key(normalized_query)
            
            # Cari pattern yang similar
            similar_patterns = []
            for pattern_data in self.popular_patterns:
                similarity = Levenshtein.jaro_winkler(pattern_key, pattern_data['pattern_key'])
                if similarity > 0.6:  # Threshold similarity
                    similar_patterns.append({
                        'pattern': pattern_data,
                        'similarity': similarity
                    })
            
            # Sort by similarity
            similar_patterns.sort(key=lambda x: x['similarity'], reverse=True)
            
            # Kumpulkan properti dari pattern yang similar
            recommended_properties = []
            seen_property_ids = set()
            
            for similar in similar_patterns[:3]:  # Ambil 3 pattern teratas
                pattern_data = similar['pattern']
                clicked_props = pattern_data.get('clicked_properties', [])
                click_counts = pattern_data.get('click_counts', {})
                
                # Sort clicked properties by click count
                sorted_props = sorted(
                    clicked_props,
                    key=lambda pid: click_counts.get(str(pid), 0),
                    reverse=True
                )
                
                for prop_id in sorted_props[:5]:  # Ambil 5 properti teratas dari pattern ini
                    if prop_id not in seen_property_ids:
                        # Cek apakah properti ini masih ada
                        prop = next((p for p in all_properties if p.id == prop_id), None)
                        if prop:
                            recommended_properties.append(prop)
                            seen_property_ids.add(prop_id)
            
            return recommended_properties[:5]  # Batasi 5 rekomendasi
            
        except Exception as e:
            print(f"Error in learning based matches: {e}")
            return []
    
    def _get_learning_based_recommendations(self, query: str, start_time) -> Dict:
        """Beri rekomendasi berdasarkan pembelajaran"""
        all_properties = Property.query.all()
        
        if not all_properties:
            return self._create_empty_search_result(query, {}, start_time, "Tidak ada properti dalam database")
        
        # Dapatkan properti populer berdasarkan CTR
        popular_properties = []
        try:
            # Query properti dengan CTR tertinggi (minimal 5 appearances)
            popular_stats = PropertyPopularity.query.filter(
                PropertyPopularity.search_appearances >= 5
            ).order_by(
                PropertyPopularity.click_through_rate.desc()
            ).limit(10).all()
            
            for stats in popular_stats:
                prop = Property.query.get(stats.property_id)
                if prop:
                    popular_properties.append(prop)
        except:
            # Fallback ke random jika error
            popular_properties = self._get_random_sample(all_properties, 5)
        
        # Jika masih kurang, tambah random
        if len(popular_properties) < 3:
            random_props = self._get_random_sample(all_properties, 5)
            for prop in random_props:
                if prop not in popular_properties:
                    popular_properties.append(prop)
        
        scored_results = []
        for prop in popular_properties[:5]:
            score = self._get_popularity_score(prop.id)
            scored_results.append({
                'property': prop,
                'score': score,
                'match_type': 'recommended',
                'match_reasons': ['Rekomendasi berdasarkan popularitas']
            })
        
        return {
            'query': query,
            'parsed_query': self._create_empty_parsed_result(query),
            'results': popular_properties[:5],
            'scored_results': scored_results,
            'total_results': len(popular_properties[:5]),
            'search_time_ms': (datetime.now() - start_time).total_seconds() * 1000,
            'success': True,
            'message': 'Rekomendasi berdasarkan pola pencarian dan popularitas'
        }
    
    def _get_popularity_score(self, property_id: int) -> int:
        """Hitung score berdasarkan popularitas"""
        try:
            popularity = PropertyPopularity.query.filter_by(property_id=property_id).first()
            if not popularity:
                return 0
            
            # Score berdasarkan kombinasi clicks dan CTR
            click_score = min(popularity.total_clicks * 2, 40)
            ctr_score = 0
            
            if popularity.click_through_rate > 0.3:
                ctr_score = 30
            elif popularity.click_through_rate > 0.2:
                ctr_score = 20
            elif popularity.click_through_rate > 0.1:
                ctr_score = 10
            
            return click_score + ctr_score
            
        except:
            return 0
    
    def _get_learning_enhanced_reasons(self, property, parsed: Dict, query: str) -> List[str]:
        """Dapatkan alasan match DENGAN faktor pembelajaran"""
        reasons = self._get_match_reasons(property, parsed, query)
        
        try:
            # Tambahkan alasan berdasarkan learning
            popularity = PropertyPopularity.query.filter_by(property_id=property.id).first()
            if popularity:
                if popularity.total_clicks > 5:
                    reasons.append(f"Populer ({popularity.total_clicks} klik)")
                
                if popularity.click_through_rate > 0.2 and popularity.search_appearances >= 5:
                    reasons.append("Tingkat konversi tinggi")
            
            # Cek jika properti ini sering diklik untuk query serupa
            normalized_query = self.normalize_query(query)['normalized']
            pattern_key = self._extract_pattern_key(normalized_query)
            pattern = SearchPattern.query.filter_by(pattern_key=pattern_key).first()
            
            if pattern:
                click_counts = pattern.get_click_counts()
                clicks = click_counts.get(str(property.id), 0)
                if clicks > 0:
                    reasons.append(f"Sering dipilih ({clicks} kali)")
            
        except:
            pass
        
        # Batasi jumlah reasons
        return reasons[:3]
    
    # ============================================
    # HELPER METHODS (SAMA DENGAN SEBELUMNYA TAPI DIPERBARUI)
    # ============================================
    
    def _calculate_match_score(self, property, parsed: Dict, query: str) -> Tuple[int, str]:
        """Hitung base score match (tanpa learning)"""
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