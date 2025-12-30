# app/utils/search_engine.py - ENHANCED FOR TECHNICAL PROPERTY ATTRIBUTES
import re
import json
import random
import hashlib
from datetime import datetime, timedelta
import Levenshtein
from typing import Dict, List, Tuple, Optional, Callable, Any
from app.models import db, Property, AttributeType, PropertyAttribute, SearchHistory, ClickHistory, SearchPattern, LearnedSynonym, PropertyPopularity
from .scoring_engine import IntelligentScoringEngine
from .cache import search_cache

class SmartSearchEngine:
    def __init__(self):
        self.threshold = 85
        self.pattern_handlers = []
        self.semantic_mappings = {}
        self.technical_mappings = {}
        self.search_history = []
        self.session_id = self._generate_session_id()
        
        # Initialize attributes BEFORE _load_data
        self.negations = []
        self.comparators = {}
        self.default_synonyms = {}
        
        # Initialize scoring engine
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
            self._load_default_synonyms()  # Ini akan set self.negations dan self.comparators
            self._load_learned_synonyms()
            self._load_semantic_mappings()
            self._load_technical_mappings()
            self._load_search_history()
            self._load_popular_patterns()
            
            print(f"Loaded {len(self.attribute_types)} attribute types")
            print(f"Loaded {len(self.semantic_mappings)} semantic mappings")
            print(f"Loaded {len(self.technical_mappings)} technical mappings")
            
        except Exception as e:
            print(f"Error loading data: {e}")
            self.attribute_types = {}
            self.default_synonyms = {}
            self.learned_synonyms = {}
            self.semantic_mappings = {}
            self.technical_mappings = {}
            self.search_history = []
            self.popular_patterns = []
    
    def _load_default_synonyms(self):
        """Sinonim default untuk bahasa Indonesia properti (diperbarui)"""
        self.default_synonyms = {
            # Lokasi
            'makassar': ['makasar', 'mks', 'kota makassar'],
            'gowa': ['kabupaten gowa', 'sungguminasa'],
            'panakkukang': ['panakukang', 'pnk'],
            'tallo': ['tallo', 'utara makassar'],
            'biringkanaya': ['biringkanaya', 'timur makassar'],
            'jenetallasa': ['jenetallasa', 'jl', 'jl residence'],
            
            # Tipe properti
            'rumah': ['house', 'hunian', 'tempat tinggal', 'home'],
            'apartemen': ['apart', 'apt', 'flat', 'unit'],
            'townhouse': ['town home', 'rumah kota'],
            'cluster': ['perumahan', 'komplek', 'perum'],
            
            # Developer
            'developer': ['pengembang', 'kontraktor', 'builder'],
            
            # Material umum
            'keramik': ['keramik lantai', 'lantai keramik', 'tegel'],
            'marmer': ['marmer', 'lantai marmer', 'granit'],
            'ubin': ['ubin', 'lantai ubin'],
            'parket': ['parket', 'kayu parket', 'lantai kayu'],
            
            # Kualitas
            'mewah': ['luxury', 'premium', 'eksklusif', 'high-end'],
            'standard': ['standar', 'biasa', 'normal'],
            'sederhana': ['sederhana', 'simple', 'minimalis'],
            
            # Kamar
            'kamar tidur': ['kamar', 'bedroom', 'k tidur', 'kt'],
            'kamar mandi': ['km', 'bathroom', 'toilet', 'wc'],
            
            # Carport & parkir
            'carport': ['garasi', 'parkiran', 'tempat parkir', 'garasi mobil'],
            'mobil': ['car', 'kendaraan', 'automobile'],
        }
        
        # Initialize negations and comparators HERE
        self.negations = ['tidak', 'bukan', 'jangan', 'tanpa', 'anti', 'non', 'tdk']
        self.comparators = {
            'kurang': '<', 'lebih': '>', 'dibawah': '<', 'di bawah': '<',
            'diatas': '>', 'di atas': '>', 'sekitar': '≈', 'max': '<=',
            'min': '>=', 'termahal': 'top_price', 'termurah': 'bottom_price',
            'paling': 'superlative', 'terbesar': 'max_size', 'terkecil': 'min_size'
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
        """Mapping kata sifat ke atribut spesifik (diperbarui)"""
        self.semantic_mappings = {
            # Kualitas umum
            'mewah': ('quality', 'mewah'),
            'luxury': ('quality', 'mewah'),
            'premium': ('quality', 'mewah'),
            'eksklusif': ('quality', 'mewah'),
            
            'standard': ('quality', 'standard'),
            'biasa': ('quality', 'standard'),
            'normal': ('quality', 'standard'),
            
            'sederhana': ('quality', 'sederhana'),
            'simple': ('quality', 'sederhana'),
            'minimalis': ('quality', 'sederhana'),
            'hemat': ('quality', 'sederhana'),
            
            # Ukuran rumah
            'besar': ('tipe_rumah', '60/120'),
            'luas': ('tipe_rumah', '60/120'),
            'rumah besar': ('tipe_rumah', '60/120'),
            
            'sedang': ('tipe_rumah', '45/90'),
            'medium': ('tipe_rumah', '45/90'),
            
            'kecil': ('tipe_rumah', '36/72'),
            'compact': ('tipe_rumah', '36/72'),
            'rumah kecil': ('tipe_rumah', '36/72'),
            
            # Material - prioritas tinggi
            'lantai keramik': ('material_lantai', 'keramik'),
            'keramik': ('material_lantai', 'keramik'),
            
            'lantai marmer': ('material_lantai', 'marmer'),
            'marmer': ('material_lantai', 'marmer'),
            'granit': ('material_lantai', 'marmer'),
            
            'lantai parket': ('material_lantai', 'parket'),
            'parket': ('material_lantai', 'parket'),
            'kayu': ('material_lantai', 'parket'),
            
            'lantai ubin': ('material_lantai', 'ubin'),
            'ubin': ('material_lantai', 'ubin'),
            
            # Pondasi
            'pondasi kuat': ('pondasi', 'fondasi beton'),
            'pondasi beton': ('pondasi', 'fondasi beton'),
            'beton': ('pondasi', 'fondasi beton'),
            
            'pondasi batu': ('pondasi', 'batu kali'),
            'batu kali': ('pondasi', 'batu kali'),
            'pondasi tradisional': ('pondasi', 'batu gunung'),
            
            # Dinding
            'dinding bata': ('dinding', 'bata merah'),
            'bata merah': ('dinding', 'bata merah'),
            'bata': ('dinding', 'bata merah'),
            
            'dinding ringan': ('dinding', 'bata ringan'),
            'hebel': ('dinding', 'bata ringan'),
            'bata ringan': ('dinding', 'bata ringan'),
            
            'batako': ('dinding', 'batako'),
            'dinding batako': ('dinding', 'batako'),
            
            # Atap
            'atap baja': ('rangka_atap', 'baja ringan'),
            'baja ringan': ('rangka_atap', 'baja ringan'),
            'atap modern': ('rangka_atap', 'baja ringan'),
            
            'atap kayu': ('rangka_atap', 'kayu'),
            'kayu atap': ('rangka_atap', 'kayu'),
            'atap tradisional': ('rangka_atap', 'kayu'),
            
            'genteng': ('penutup_atap', 'genteng tanah'),
            'genteng tanah': ('penutup_atap', 'genteng tanah'),
            'genteng klasik': ('penutup_atap', 'genteng tanah'),
            
            'genteng beton': ('penutup_atap', 'genteng beton'),
            'genteng modern': ('penutup_atap', 'genteng beton'),
            
            'atap spandek': ('penutup_atap', 'spandek'),
            'spandek': ('penutup_atap', 'spandek'),
            'atap metal': ('penutup_atap', 'metal'),
            
            # Listrik
            'listrik kecil': ('listrik', 'PLN 900 W'),
            'listrik 900': ('listrik', 'PLN 900 W'),
            '900 watt': ('listrik', 'PLN 900 W'),
            
            'listrik sedang': ('listrik', 'PLN 1300 W'),
            'listrik 1300': ('listrik', 'PLN 1300 W'),
            '1300 watt': ('listrik', 'PLN 1300 W'),
            
            'listrik besar': ('listrik', 'PLN 2200 W'),
            'listrik 2200': ('listrik', 'PLN 2200 W'),
            '2200 watt': ('listrik', 'PLN 2200 W'),
            'listrik kuat': ('listrik', 'PLN 2200 W'),
            
            # Jalan
            'jalan bagus': ('kondisi_jalan', 'beton'),
            'jalan beton': ('kondisi_jalan', 'beton'),
            'jalan mulus': ('kondisi_jalan', 'beton'),
            
            'jalan aspal': ('kondisi_jalan', 'aspal'),
            'aspal': ('kondisi_jalan', 'aspal'),
            
            'jalan tanah': ('kondisi_jalan', 'sirtu'),
            'jalan sirtu': ('kondisi_jalan', 'sirtu'),
            'jalan biasa': ('kondisi_jalan', 'sirtu'),
            
            # Carport
            'carport beton': ('jenis_carport', 'rabat beton'),
            'carport paving': ('jenis_carport', 'paving'),
            'carport batu': ('jenis_carport', 'batu'),
            
            # Air
            'air pdam': ('sumber_air', 'PDAM'),
            'air ledeng': ('sumber_air', 'PDAM'),
            'air kota': ('sumber_air', 'PDAM'),
            
            'air sumur': ('sumber_air', 'sumur'),
            'sumur': ('sumber_air', 'sumur'),
            'sumur bor': ('sumber_air', 'sumur bor'),
            
            # Sanitair
            'kloset duduk': ('sanitair', 'kloset duduk'),
            'kloset modern': ('sanitair', 'kloset duduk'),
            
            'kloset jongkok': ('sanitair', 'kloset jongkok'),
            'kloset tradisional': ('sanitair', 'kloset jongkok'),
            
            # Plafon
            'plafon gypsum': ('plafon', 'gypsum'),
            'gypsum': ('plafon', 'gypsum'),
            'plafon modern': ('plafon', 'gypsum'),
            
            'plafon eternit': ('plafon', 'eternit'),
            'eternit': ('plafon', 'eternit'),
            'plafon standar': ('plafon', 'eternit'),
            
            'plafon pvc': ('plafon', 'PVC'),
            'plafon plastik': ('plafon', 'PVC'),
        }
    
    def _load_technical_mappings(self):
        """Mapping untuk atribut teknis yang spesifik"""
        self.technical_mappings = {
            # Format: "attribute_name": {"display_name": "Display Name", "keywords": []}
            "nama_developer": {
                "display_name": "Nama Developer",
                "keywords": ["developer", "pengembang", "kontraktor", "builder", "pt", "cv"]
            },
            "tipe_rumah": {
                "display_name": "Tipe Rumah",
                "keywords": ["tipe", "type", "ukuran rumah", "luas bangunan", "luas tanah"]
            },
            "pondasi": {
                "display_name": "Pondasi",
                "keywords": ["pondasi", "fondasi", "dasar rumah", "alas rumah"]
            },
            "material_lantai": {
                "display_name": "Material Lantai",
                "keywords": ["lantai", "floor", "material lantai", "jenis lantai"]
            },
            "ukuran_lantai": {
                "display_name": "Ukuran Lantai (cm)",
                "keywords": ["ukuran lantai", "size lantai", "dimensi lantai", "cm lantai"]
            },
            "dinding": {
                "display_name": "Dinding",
                "keywords": ["dinding", "wall", "tembok", "material dinding"]
            },
            "dinding_dicat": {
                "display_name": "Dinding Sudah Dicat",
                "keywords": ["dicat", "cat", "paint", "warna dinding", "finishing"]
            },
            "rangka_atap": {
                "display_name": "Rangka Atap",
                "keywords": ["rangka atap", "atap", "roof frame", "struktur atap"]
            },
            "penutup_atap": {
                "display_name": "Penutup Atap",
                "keywords": ["penutup atap", "genteng", "atap", "roof cover", "material atap"]
            },
            "kusen": {
                "display_name": "Kusen",
                "keywords": ["kusen", "frame", "bentuk jendela", "rangka jendela"]
            },
            "daun_pintu": {
                "display_name": "Daun Pintu",
                "keywords": ["daun pintu", "pintu", "door", "jenis pintu"]
            },
            "pintu_km": {
                "display_name": "Pintu Kamar Mandi",
                "keywords": ["pintu km", "pintu kamar mandi", "bathroom door", "pintu toilet"]
            },
            "rangka_plafon": {
                "display_name": "Rangka Plafon",
                "keywords": ["rangka plafon", "plafon", "ceiling frame", "struktur plafon"]
            },
            "plafon": {
                "display_name": "Plafon",
                "keywords": ["plafon", "ceiling", "langit-langit", "penutup plafon"]
            },
            "sanitair": {
                "display_name": "Sanitair / Kloset",
                "keywords": ["sanitair", "kloset", "toilet", "wc", "bathroom fixture"]
            },
            "sumber_air": {
                "display_name": "Sumber Air Bersih",
                "keywords": ["sumber air", "air bersih", "water source", "air minum"]
            },
            "listrik": {
                "display_name": "Listrik",
                "keywords": ["listrik", "electricity", "daya", "watt", "power"]
            },
            "kondisi_jalan": {
                "display_name": "Kondisi Jalan",
                "keywords": ["kondisi jalan", "jalan", "road", "access road", "akses jalan"]
            },
            "jumlah_kamar_tidur": {
                "display_name": "Jumlah Kamar Tidur",
                "keywords": ["kamar tidur", "bedroom", "jumlah kamar", "k tidur", "kt"]
            },
            "jumlah_kamar_mandi": {
                "display_name": "Jumlah Kamar Mandi",
                "keywords": ["kamar mandi", "bathroom", "jumlah km", "kamar mandi", "toilet"]
            },
            "kapasitas_carport": {
                "display_name": "Kapasitas Carport (mobil)",
                "keywords": ["carport", "garasi", "parkir", "tempat parkir", "kapasitas mobil"]
            },
            "jenis_carport": {
                "display_name": "Jenis Carport",
                "keywords": ["jenis carport", "material carport", "lantai carport", "parking area"]
            },
            "kanopi": {
                "display_name": "Kanopi",
                "keywords": ["kanopi", "canopy", "overhang", "pelindung", "shade"]
            },
            "struktur": {
                "display_name": "Struktur Bangunan",
                "keywords": ["struktur", "structure", "bangunan", "construction", "building structure"]
            }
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
        """Daftarkan semua pattern handler untuk atribut teknis"""
        # Pattern 1: Developer-specific search
        self._register_pattern(
            pattern=r'(developer|pengembang|pt|cv)\s+([a-zA-Z0-9\s]+)',
            handler=self._handle_developer_search,
            priority=1
        )
        
        # Pattern 2: Tipe rumah
        self._register_pattern(
            pattern=r'(tipe|type|ukuran)\s+(rumah|house)?\s*(\d+\/\d+)',
            handler=self._handle_house_type,
            priority=1
        )
        
        # Pattern 3: Material search
        self._register_pattern(
            pattern=r'(lantai|dinding|atap|plafon)\s+(\w+)',
            handler=self._handle_material_search,
            priority=1
        )
        
        # Pattern 4: Kamar count
        self._register_pattern(
            pattern=r'(\d+)\s+(kamar\s+tidur|kamar\s+mandi|km|kt)',
            handler=self._handle_room_count,
            priority=1
        )
        
        # Pattern 5: Listrik/wattage
        self._register_pattern(
            pattern=r'(listrik|daya|watt)\s+(\d+)',
            handler=self._handle_electricity,
            priority=1
        )
        
        # Pattern 6: Carport/capacity
        self._register_pattern(
            pattern=r'(carport|garasi|parkir)\s+(\d+)\s+(mobil|car)?',
            handler=self._handle_carport,
            priority=1
        )
        
        # Pattern 7: Price range with location
        self._register_pattern(
            pattern=r'(rumah|house)\s+(di|di\s+)?([a-zA-Z\s]+)\s+(harga|rp)?\s*([\d\.,]+)\s*(juta|m|miliar)?',
            handler=self._handle_price_location,
            priority=1
        )
        
        # Pattern 8: Multiple criteria with "dan"
        self._register_pattern(
            pattern=r'(rumah|house)\s+(dengan|with|yang)\s+([^,]+)\s+dan\s+([^,]+)',
            handler=self._handle_multiple_criteria,
            priority=2
        )
        
        # Pattern 9: Simple material request
        self._register_pattern(
            pattern=r'(ingin|mau|cari)\s+(rumah|house)\s+(dengan|with)\s+(\w+)',
            handler=self._handle_simple_request,
            priority=3
        )
        
        # Pattern 10: Location-based search
        self._register_pattern(
            pattern=r'(rumah|apartemen|property)\s+(di|in|at)\s+([a-zA-Z\s]+)',
            handler=self._handle_location_search,
            priority=2
        )
    
    def _register_pattern(self, pattern: str, handler: Callable, priority: int = 1):
        """Registrasi pattern baru"""
        compiled_pattern = re.compile(pattern, re.IGNORECASE)
        self.pattern_handlers.append({
            'pattern': compiled_pattern,
            'handler': handler,
            'priority': priority
        })
        # Sort by priority (higher first)
        self.pattern_handlers.sort(key=lambda x: x['priority'], reverse=True)
    
    # ============================================
    # PATTERN HANDLERS - UPDATED FOR TECHNICAL ATTRIBUTES
    # ============================================
    
    def _handle_developer_search(self, query: str, normalized: Dict, match):
        """Handle: developer PT. Anugrah, pengembang PT. Cahaya"""
        keywords = self._extract_keywords(normalized)
        groups = match.groups()
        developer_type = groups[0] if groups[0] else ""
        developer_name = groups[1] if groups[1] else ""
        
        return {
            'original_query': query,
            'normalized_query': normalized['normalized'],
            'filters': {
                'text_search': normalized['normalized'],
                'attributes': {},
                'price': None,
                'location': None,
                'must_have': ['nama_developer'],
                'must_not_have': [],
                'developer_name': developer_name.strip()
            },
            'extracted_data': {
                'attributes': [{
                    'attribute': 'nama_developer',
                    'display_name': 'Nama Developer',
                    'value': developer_name.strip(),
                    'confidence': 0.9,
                    'source': 'pattern'
                }],
                'keywords': keywords
            },
            'confidence': 0.85,
            'pattern_name': 'developer_search'
        }
    
    def _handle_house_type(self, query: str, normalized: Dict, match):
        """Handle: tipe 36/72, type 45/90"""
        keywords = self._extract_keywords(normalized)
        groups = match.groups()
        house_type = groups[2] if len(groups) > 2 else ""  # e.g., "36/72"
        
        # Map to attribute value
        type_mapping = {
            '36/72': '36/72',
            '45/90': '45/90', 
            '60/120': '60/120',
            '54/120': '54/120'
        }
        
        if house_type in type_mapping:
            return {
                'original_query': query,
                'normalized_query': normalized['normalized'],
                'filters': {
                    'text_search': normalized['normalized'],
                    'attributes': {'tipe_rumah': type_mapping[house_type]},
                    'price': None,
                    'location': None,
                    'must_have': [],
                    'must_not_have': []
                },
                'extracted_data': {
                    'attributes': [{
                        'attribute': 'tipe_rumah',
                        'display_name': 'Tipe Rumah',
                        'value': type_mapping[house_type],
                        'confidence': 0.95,
                        'source': 'pattern'
                    }],
                    'keywords': keywords
                },
                'confidence': 0.95,
                'pattern_name': 'house_type'
            }
        
        return self._parse_general_query(query, normalized)
    
    def _handle_material_search(self, query: str, normalized: Dict, match):
        """Handle: lantai keramik, dinding bata, atap baja"""
        keywords = self._extract_keywords(normalized)
        groups = match.groups()
        material_type = groups[0] if groups[0] else ""  # e.g., "lantai"
        material_value = groups[1] if groups[1] else ""  # e.g., "keramik"
        
        # Map material type to attribute name
        type_to_attribute = {
            'lantai': 'material_lantai',
            'dinding': 'dinding',
            'atap': 'penutup_atap',
            'plafon': 'plafon'
        }
        
        if material_type in type_to_attribute:
            attribute_name = type_to_attribute[material_type]
            
            # Map material value to valid option
            value_mapping = self._get_value_mapping_for_attribute(attribute_name, material_value)
            
            if value_mapping:
                return {
                    'original_query': query,
                    'normalized_query': normalized['normalized'],
                    'filters': {
                        'text_search': normalized['normalized'],
                        'attributes': {attribute_name: value_mapping},
                        'price': None,
                        'location': None,
                        'must_have': [],
                        'must_not_have': []
                    },
                    'extracted_data': {
                        'attributes': [{
                            'attribute': attribute_name,
                            'display_name': self.technical_mappings.get(attribute_name, {}).get('display_name', attribute_name),
                            'value': value_mapping,
                            'confidence': 0.85,
                            'source': 'pattern'
                        }],
                        'keywords': keywords
                    },
                    'confidence': 0.85,
                    'pattern_name': 'material_search'
                }
        
        return self._parse_general_query(query, normalized)
    
    def _handle_room_count(self, query: str, normalized: Dict, match):
        """Handle: 2 kamar tidur, 3 kamar mandi"""
        keywords = self._extract_keywords(normalized)
        groups = match.groups()
        count = groups[0] if groups[0] else "0"
        room_type = groups[1] if groups[1] else ""
        
        # Determine attribute based on room type
        if 'kamar tidur' in room_type or 'kt' in room_type:
            attribute_name = 'jumlah_kamar_tidur'
            display_name = 'Jumlah Kamar Tidur'
        elif 'kamar mandi' in room_type or 'km' in room_type:
            attribute_name = 'jumlah_kamar_mandi'
            display_name = 'Jumlah Kamar Mandi'
        else:
            return self._parse_general_query(query, normalized)
        
        return {
            'original_query': query,
            'normalized_query': normalized['normalized'],
            'filters': {
                'text_search': normalized['normalized'],
                'attributes': {attribute_name: count},
                'price': None,
                'location': None,
                'must_have': [],
                'must_not_have': []
            },
            'extracted_data': {
                'attributes': [{
                    'attribute': attribute_name,
                    'display_name': display_name,
                    'value': count,
                    'confidence': 0.9,
                    'source': 'pattern'
                }],
                'keywords': keywords
            },
            'confidence': 0.9,
            'pattern_name': 'room_count'
        }
    
    def _handle_electricity(self, query: str, normalized: Dict, match):
        """Handle: listrik 1300, daya 2200 watt"""
        keywords = self._extract_keywords(normalized)
        groups = match.groups()
        wattage = groups[1] if groups[1] else "0"
        
        # Map wattage to attribute value
        wattage_mapping = {
            '900': 'PLN 900 W',
            '1300': 'PLN 1300 W', 
            '2200': 'PLN 2200 W'
        }
        
        if wattage in wattage_mapping:
            return {
                'original_query': query,
                'normalized_query': normalized['normalized'],
                'filters': {
                    'text_search': normalized['normalized'],
                    'attributes': {'listrik': wattage_mapping[wattage]},
                    'price': None,
                    'location': None,
                    'must_have': [],
                    'must_not_have': []
                },
                'extracted_data': {
                    'attributes': [{
                        'attribute': 'listrik',
                        'display_name': 'Listrik',
                        'value': wattage_mapping[wattage],
                        'confidence': 0.9,
                        'source': 'pattern'
                    }],
                    'keywords': keywords
                },
                'confidence': 0.9,
                'pattern_name': 'electricity'
            }
        
        return self._parse_general_query(query, normalized)
    
    def _handle_carport(self, query: str, normalized: Dict, match):
        """Handle: carport 2 mobil, garasi 1 mobil"""
        keywords = self._extract_keywords(normalized)
        groups = match.groups()
        capacity = groups[1] if groups[1] else "0"
        
        return {
            'original_query': query,
            'normalized_query': normalized['normalized'],
            'filters': {
                'text_search': normalized['normalized'],
                'attributes': {'kapasitas_carport': capacity},
                'price': None,
                'location': None,
                'must_have': [],
                'must_not_have': []
            },
            'extracted_data': {
                'attributes': [{
                    'attribute': 'kapasitas_carport',
                    'display_name': 'Kapasitas Carport (mobil)',
                    'value': capacity,
                    'confidence': 0.9,
                    'source': 'pattern'
                }],
                'keywords': keywords
            },
            'confidence': 0.9,
            'pattern_name': 'carport'
        }
    
    def _handle_price_location(self, query: str, normalized: Dict, match):
        """Handle: rumah di Gowa harga 750 juta"""
        keywords = self._extract_keywords(normalized)
        groups = match.groups()
        location = groups[2] if len(groups) > 2 else ""
        price_str = groups[4] if len(groups) > 4 else "0"
        unit = groups[5] if len(groups) > 5 else ""
        
        # Convert price
        try:
            price = float(price_str.replace(',', '').replace('.', ''))
            if unit == 'juta':
                price *= 1000000
            elif unit == 'm' or unit == 'miliar':
                price *= 1000000000
        except:
            price = 0
        
        return {
            'original_query': query,
            'normalized_query': normalized['normalized'],
            'filters': {
                'text_search': normalized['normalized'],
                'attributes': {},
                'price': {
                    'value': price,
                    'operator': '≈',
                    'margin': 0.2
                },
                'location': location.strip(),
                'must_have': [],
                'must_not_have': []
            },
            'extracted_data': {
                'attributes': [],
                'keywords': keywords
            },
            'confidence': 0.8 if price > 0 else 0.5,
            'pattern_name': 'price_location'
        }
    
    def _handle_multiple_criteria(self, query: str, normalized: Dict, match):
        """Handle: rumah dengan lantai keramik dan 3 kamar tidur"""
        keywords = self._extract_keywords(normalized)
        groups = match.groups()
        criteria1 = groups[2] if len(groups) > 2 else ""
        criteria2 = groups[3] if len(groups) > 3 else ""
        
        # Parse both criteria
        attributes = {}
        extracted_attrs = []
        
        for criteria in [criteria1, criteria2]:
            # Try to map criteria to attribute
            mapped = self._map_criteria_to_attribute(criteria.strip())
            if mapped:
                attr_name, attr_value = mapped
                attributes[attr_name] = attr_value
                extracted_attrs.append({
                    'attribute': attr_name,
                    'display_name': self.technical_mappings.get(attr_name, {}).get('display_name', attr_name),
                    'value': attr_value,
                    'confidence': 0.8,
                    'source': 'pattern'
                })
        
        return {
            'original_query': query,
            'normalized_query': normalized['normalized'],
            'filters': {
                'text_search': normalized['normalized'],
                'attributes': attributes,
                'price': None,
                'location': None,
                'must_have': [],
                'must_not_have': []
            },
            'extracted_data': {
                'attributes': extracted_attrs,
                'keywords': keywords
            },
            'confidence': 0.8 if attributes else 0.5,
            'pattern_name': 'multiple_criteria'
        }
    
    def _handle_simple_request(self, query: str, normalized: Dict, match):
        """Handle: ingin rumah dengan keramik, mau rumah marmer"""
        keywords = self._extract_keywords(normalized)
        groups = match.groups()
        material = groups[3] if len(groups) > 3 else ""
        
        # Map material to attribute
        material_mappings = {
            'keramik': ('material_lantai', 'keramik'),
            'marmer': ('material_lantai', 'marmer'),
            'parket': ('material_lantai', 'parket'),
            'ubin': ('material_lantai', 'ubin'),
            'bata': ('dinding', 'bata merah'),
            'hebel': ('dinding', 'bata ringan'),
            'batako': ('dinding', 'batako'),
            'baja': ('rangka_atap', 'baja ringan'),
            'kayu': ('rangka_atap', 'kayu'),
            'genteng': ('penutup_atap', 'genteng tanah'),
            'spandek': ('penutup_atap', 'spandek'),
            'metal': ('penutup_atap', 'metal'),
            'gypsum': ('plafon', 'gypsum'),
            'eternit': ('plafon', 'eternit')
        }
        
        if material in material_mappings:
            attr_name, attr_value = material_mappings[material]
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
                        'display_name': self.technical_mappings.get(attr_name, {}).get('display_name', attr_name),
                        'value': attr_value,
                        'confidence': 0.8,
                        'source': 'pattern'
                    }],
                    'keywords': keywords
                },
                'confidence': 0.8,
                'pattern_name': 'simple_request'
            }
        
        return self._parse_general_query(query, normalized)
    
    def _handle_location_search(self, query: str, normalized: Dict, match):
        """Handle: rumah di Makassar, apartemen di Gowa"""
        keywords = self._extract_keywords(normalized)
        groups = match.groups()
        location = groups[2] if len(groups) > 2 else ""
        
        return {
            'original_query': query,
            'normalized_query': normalized['normalized'],
            'filters': {
                'text_search': normalized['normalized'],
                'attributes': {},
                'price': None,
                'location': location.strip(),
                'must_have': [],
                'must_not_have': []
            },
            'extracted_data': {
                'attributes': [],
                'keywords': keywords
            },
            'confidence': 0.9,
            'pattern_name': 'location_search'
        }
    
    # ============================================
    # HELPER METHODS
    # ============================================
    
    def _get_value_mapping_for_attribute(self, attribute_name: str, value: str) -> Optional[str]:
        """Map value ke valid option untuk attribute"""
        try:
            if attribute_name in self.attribute_types:
                attr_type = self.attribute_types[attribute_name]
                if attr_type.input_type == 'select' and attr_type.options:
                    options = json.loads(attr_type.options)
                    
                    # Exact match
                    if value in options:
                        return value
                    
                    # Partial match
                    for option in options:
                        if value in option or option in value:
                            return option
                    
                    # Similarity match
                    for option in options:
                        similarity = Levenshtein.jaro_winkler(value, option)
                        if similarity > 0.8:
                            return option
        except:
            pass
        return None
    
    def _map_criteria_to_attribute(self, criteria: str) -> Optional[Tuple[str, str]]:
        """Map kriteria text ke (attribute_name, attribute_value)"""
        # Check semantic mappings first
        if criteria in self.semantic_mappings:
            return self.semantic_mappings[criteria]
        
        # Check for number patterns (e.g., "3 kamar")
        room_pattern = re.search(r'(\d+)\s+(kamar|km|kt)', criteria)
        if room_pattern:
            count = room_pattern.group(1)
            room_type = room_pattern.group(2)
            if 'kamar' in room_type or 'kt' in room_type:
                return ('jumlah_kamar_tidur', count)
            elif 'km' in room_type:
                return ('jumlah_kamar_mandi', count)
        
        # Check for material patterns
        for keyword, mapping in self.semantic_mappings.items():
            if keyword in criteria:
                return mapping
        
        return None
    
    def normalize_query(self, query: str) -> Dict:
        """Normalisasi query"""
        if not query or not isinstance(query, str):
            return {'original': '', 'normalized': '', 'tokens': [], 'word_count': 0}
        
        try:
            query = query.lower()
            query = re.sub(r'[^\w\s\/]', ' ', query)  # Allow slashes for tipe rumah
            query = re.sub(r'\s+', ' ', query).strip()
            
            if not query:
                return {'original': query, 'normalized': '', 'tokens': [], 'word_count': 0}
            
            # Abbreviation expansion
            abbreviation_map = {
                'jln': 'jalan', 'jl': 'jalan', 'dkt': 'dekat',
                'mks': 'makassar', 'apt': 'apartemen', 'rmh': 'rumah',
                'km': 'kamar mandi', 'kt': 'kamar tidur', 'pt': '',
                'cv': '', 'tbh': 'tambahan', 'ls': 'luas',
                'lb': 'luas bangunan', 'lt': 'luas tanah'
            }
            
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
        """Parse query menggunakan pattern matching"""
        try:
            normalized = self.normalize_query(query)
            
            # Coba semua pattern handlers (dari priority tertinggi)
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
    
    def _parse_general_query(self, query: str, normalized: Dict) -> Dict:
        """Parse untuk query umum"""
        keywords = self._extract_keywords(normalized)
        
        # Cari semantic mappings dalam query
        attributes = []
        for keyword, (attr_name, attr_value) in self.semantic_mappings.items():
            if keyword in normalized['normalized'] and attr_name in self.attribute_types:
                attributes.append({
                    'attribute': attr_name,
                    'display_name': self.technical_mappings.get(attr_name, {}).get('display_name', attr_name),
                    'value': attr_value,
                    'confidence': 0.7,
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
        
        # Tambah attributes dari semantic mappings
        for attr in attributes:
            filters['attributes'][attr['attribute']] = attr['value']
        
        # Tambah location jika ada
        if keywords['locations']:
            filters['location'] = keywords['locations'][0]
        
        # Check for price in query
        price_match = re.search(r'(\d+)\s*(juta|m|miliar)?', normalized['normalized'])
        if price_match:
            price_str = price_match.group(1)
            unit = price_match.group(2) if price_match.group(2) else ""
            
            try:
                price = float(price_str)
                if unit == 'juta':
                    price *= 1000000
                elif unit == 'm' or unit == 'miliar':
                    price *= 1000000000
                
                filters['price'] = {
                    'value': price,
                    'operator': '≈',
                    'margin': 0.3
                }
            except:
                pass
        
        # Check for superlatives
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
            'confidence': 0.7 if attributes or filters['location'] else 0.5,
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
        """Extract keywords dari query"""
        result = {
            'locations': [],
            'price_range': None,
            'keywords': query_data['tokens'],
            'negations': [],
            'property_types': [],
            'materials': [],
            'numbers': []
        }
        
        try:
            tokens = query_data['tokens']
            
            # Location extraction
            locations = ['makassar', 'gowa', 'panakkukang', 'tallo', 'biringkanaya', 
                        'jenetallasa', 'bontomarannu', 'sungguminasa', 'sudirman']
            
            for token in tokens:
                for loc in locations:
                    if loc in token:
                        result['locations'].append(loc)
                
                # Property types
                if token in ['rumah', 'apartemen', 'townhouse', 'villa', 'cluster']:
                    result['property_types'].append(token)
                
                # Negations
                if token in self.negations:
                    result['negations'].append(token)
                
                # Materials
                materials = ['keramik', 'marmer', 'parket', 'ubin', 'bata', 'hebel', 
                           'batako', 'baja', 'kayu', 'genteng', 'spandek', 'metal',
                           'gypsum', 'eternit', 'pvc', 'aluminium']
                if token in materials:
                    result['materials'].append(token)
                
                # Numbers
                if re.match(r'^\d+$', token):
                    result['numbers'].append(token)
                
                # Price patterns
                price_patterns = [
                    (r'(\d+)\s*juta', lambda m: int(m.group(1)) * 1000000),
                    (r'(\d+)\s*m', lambda m: int(m.group(1)) * 1000000),
                    (r'(\d+)\s*miliar', lambda m: int(m.group(1)) * 1000000000),
                ]
                
                for pattern, converter in price_patterns:
                    match = re.search(pattern, token)
                    if match:
                        price_value = converter(match)
                        result['price_range'] = {
                            'value': price_value,
                            'operator': '≈',
                            'context': token
                        }
                    
        except Exception as e:
            print(f"Error extracting keywords: {e}")
        
        return result
    
    # ============================================
    # SEARCH METHODS (SAMA DENGAN SEBELUMNYA)
    # ============================================
    
    def search(self, query: str, limit: int = 50) -> Dict:
        """Search dengan intelligent scoring DAN cache fix"""
        start_time = datetime.now()
        
        # Generate cache key yang konsisten
        cache_key = f"search:{hashlib.md5(query.strip().lower().encode()).hexdigest()}:{limit}"
        
        # Cek cache dulu
        cached_result = search_cache.get_search_result(query, limit)
        
        if cached_result and isinstance(cached_result, dict):
            print(f"[CACHE HIT] Search: {query}")
            cached_result['cached'] = True
            cached_result['search_time_ms'] = (datetime.now() - start_time).total_seconds() * 1000
            return cached_result
        
        print(f"[CACHE MISS] Search: {query}")
        
        try:
            if not query or not query.strip():
                return self._get_learning_based_recommendations(query, start_time)
            
            parsed = self.parse_natural_language(query)
            
            page = 1
            per_page = 100  # Limit untuk search result awal
            
            base_query = Property.query
            
            if parsed.get('filters', {}).get('location'):
                location = parsed['filters']['location']
                base_query = base_query.filter(Property.location.ilike(f'%{location}%'))
            
            total_count = base_query.count()

            # Jika terlalu banyak, batasi
            if total_count > 1000:
                # Untuk performance, limit ke 1000 pertama
                properties = base_query.limit(1000).all()
            else:
                properties = base_query.all()
            
            # Debug info
            if 'pattern_name' in parsed:
                print(f"Query '{query}' matched pattern: {parsed['pattern_name']}")
            
            all_properties = Property.query.all()
            
            if not all_properties:
                return self._create_empty_search_result(query, parsed, start_time, "Tidak ada properti dalam database")
            
            # Get relevant properties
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
            
            # Calculate scores
            scored_results = []
            for prop in relevant_properties[:limit]:
                # Prepare context for scoring
                context = self._get_scoring_context(prop.id, query)
                
                # Use scoring engine
                score, match_type, scoring_details = self.scoring_engine.calculate_property_score(
                    property=prop,
                    parsed_query=parsed,
                    original_query=query,
                    context=context
                )
                
                # Add learning bonus
                learning_bonus = self._calculate_learning_bonus(prop.id, query, parsed)
                final_score = min(100, score + learning_bonus)
                
                # Record appearance for CTR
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
            
            result = {
                'query': query,
                'parsed_query': parsed,
                'results': [r['property'] for r in scored_results],
                'scored_results': scored_results,
                'total_results': len(scored_results),
                'total_in_database': total_count,
                'search_time_ms': (datetime.now() - start_time).total_seconds() * 1000,
                'success': True,
                'message': f"Ditemukan {len(scored_results)} properti dari total {total_count}",
                'cached': False
            }
            
            # SIMPAN KE CACHE - fix bug
            if scored_results and len(scored_results) > 0:
                # Create cache-safe version (tanpa SQLAlchemy objects)
                cacheable_result = {
                    'query': query,
                    'parsed_query': parsed,
                    'total_results': len(scored_results),
                    'total_in_database': total_count,
                    'success': True,
                    'message': f"Ditemukan {len(scored_results)} properti dari total {total_count}",
                    'cached': False,  # Ini akan jadi True saat di-retrieve dari cache
                    'search_time_ms': result['search_time_ms']
                }
                search_cache.set_search_result(query, cacheable_result, limit)
            
            return result
            
        except Exception as e:
            print(f"Search error: {e}")
            import traceback
            traceback.print_exc()
            return self._create_error_result(query, e, start_time)
    
    def _is_relevant(self, property, filters: Dict, query: str, pattern_name: str = None) -> bool:
        """Cek apakah properti relevan dengan query"""
        try:
            query_lower = query.lower()
            property_attrs = {a.attribute_type.name: a.value for a in property.attributes}
            
            # Check attribute filters
            matched_attrs = 0
            total_attrs = len(filters.get('attributes', {}))
            
            for attr_name, expected_value in filters.get('attributes', {}).items():
                if attr_name in property_attrs and property_attrs[attr_name] == expected_value:
                    matched_attrs += 1
            
            # At least one attribute match required
            if total_attrs > 0 and matched_attrs == 0:
                return False
            
            # Check location
            if filters.get('location'):
                loc = filters['location'].lower()
                if loc not in property.location.lower():
                    # Try partial match
                    if not any(loc in word.lower() for word in property.location.split(',')):
                        return False
            
            # Check must_have attributes
            for attr_name in filters.get('must_have', []):
                if attr_name not in property_attrs:
                    return False
            
            # Check developer name if specified
            if filters.get('developer_name'):
                dev_name = filters['developer_name'].lower()
                dev_attr = property_attrs.get('nama_developer', '').lower()
                if dev_name not in dev_attr:
                    return False
            
            return True
            
        except Exception as e:
            print(f"Error in _is_relevant: {e}")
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
    
    def _extract_pattern_key(self, normalized_query: str) -> str:
        """Extract pattern key dari query"""
        try:
            # Remove stopwords
            stopwords = {'yang', 'di', 'dan', 'untuk', 'dengan', 'pada', 'ke', 'dari', 'apa', 'dimana'}
            tokens = [token for token in normalized_query.split() if token not in stopwords]
            
            # Sort for consistency
            tokens.sort()
            
            # Take first 4 tokens
            key_tokens = tokens[:4]
            
            if not key_tokens:
                return normalized_query[:100]
            
            return ' '.join(key_tokens)
        except:
            return normalized_query[:100]
    
    def record_click(self, query: str, property_id: int):
        """Catat klik pada properti"""
        try:
            normalized_query = self.normalize_query(query)['normalized']
            
            # Save to ClickHistory
            click = ClickHistory(
                query=normalized_query[:500],
                property_id=property_id,
                session_id=self.session_id,
                clicked_at=datetime.utcnow()
            )
            db.session.add(click)
            
            # Update SearchPattern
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
                queries = pattern.get_original_queries()
                if query[:200] not in queries:
                    queries.append(query[:200])
                    pattern.original_queries = json.dumps(queries[:50])
            
            pattern.usage_count += 1
            pattern.last_used = datetime.utcnow()
            pattern.add_click(property_id)
            
            # Update PropertyPopularity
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
            
            db.session.commit()
            print(f"Recorded click: query='{normalized_query}', property={property_id}")
            
            # Reload data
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
                bonus += min(clicks * 2, 10)
            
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
    
    def _get_learning_based_recommendations(self, query: str, start_time) -> Dict:
        """Beri rekomendasi berdasarkan pembelajaran"""
        all_properties = Property.query.all()
        
        if not all_properties:
            return self._create_empty_search_result(query, {}, start_time, "Tidak ada properti dalam database")
        
        # Get popular properties by CTR
        popular_properties = []
        try:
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
            # Fallback to random
            popular_properties = self._get_random_sample(all_properties, 5)
        
        # Add random if not enough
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
    
    def _get_random_sample(self, properties: List, count: int = 5) -> List:
        """Dapatkan sampel acak"""
        try:
            if len(properties) <= count:
                return list(properties)
            return random.sample(properties, count)
        except:
            return properties[:count]
    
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
        """Log pencarian ke database"""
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
            
            # Technical property suggestions
            technical_suggestions = [
                "rumah lantai keramik",
                "rumah tipe 36/72",
                "developer PT. Anugrah",
                "rumah dengan 3 kamar tidur",
                "carport 2 mobil",
                "listrik 1300 watt",
                "rumah di Gowa",
                "pondasi batu kali",
                "dinding bata ringan",
                "atap baja ringan",
                "plafon gypsum",
                "kloset duduk",
                "sumber air PDAM",
                "jalan aspal",
                "kanopi baja ringan"
            ]
            
            for suggestion in technical_suggestions:
                if partial_lower in suggestion.lower():
                    suggestions.append(suggestion)
            
            # Attribute-based suggestions
            for attr_name, attr_info in self.technical_mappings.items():
                display_name = attr_info.get('display_name', attr_name)
                if partial_lower in display_name.lower():
                    suggestions.append(f"{display_name} ...")
            
            # Location suggestions
            locations = ['Makassar', 'Gowa', 'Panakkukang', 'Tallo', 'Biringkanaya', 
                        'Jenetallasa', 'Bontomarannu', 'Sungguminasa', 'Sudirman']
            for loc in locations:
                if partial_lower in loc.lower():
                    suggestions.append(f"di {loc}")
            
            return list(dict.fromkeys(suggestions))[:8]
            
        except Exception as e:
            print(f"Error getting search suggestions: {e}")
            return []