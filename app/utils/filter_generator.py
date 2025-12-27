"""
DYNAMIC FILTER GENERATOR FOR PROPERTY SEARCH
Author: AI Property Search System
Version: 1.0
"""

import json
from typing import Dict, List, Any, Optional
from app.models import db
from app.models import AttributeType, PropertyAttribute


class DynamicFilterGenerator:
    """Generate dynamic filters from database attribute types"""
    
    def __init__(self):
        self.filter_types = {}
        self.load_filters()
    
    def load_filters(self):
        """Load all attribute types and generate filter configurations"""
        try:
            attribute_types = AttributeType.query.all()
            self.filter_types = {}
            
            for attr_type in attribute_types:
                self.filter_types[attr_type.name] = {
                    'id': attr_type.id,
                    'name': attr_type.name,
                    'display_name': attr_type.display_name,
                    'input_type': attr_type.input_type,
                    'options': attr_type.get_options_list() if attr_type.input_type == 'select' else [],
                    'values': self._get_attribute_values(attr_type.name)
                }
            
            print(f"Loaded {len(self.filter_types)} dynamic filters")
            
        except Exception as e:
            print(f"Error loading filters: {e}")
            self.filter_types = {}
    
    def _get_attribute_values(self, attribute_name: str) -> List[str]:
        """Get all unique values for an attribute"""
        try:
            # Get attribute type ID
            attr_type = AttributeType.query.filter_by(name=attribute_name).first()
            if not attr_type:
                return []
            
            # Query unique values
            results = db.session.query(PropertyAttribute.value)\
                .filter_by(attribute_type_id=attr_type.id)\
                .distinct()\
                .all()
            
            return [str(r[0]) for r in results if r[0]]
        except:
            return []
    
    def get_filters_for_display(self) -> List[Dict]:
        """Get filters formatted for template display"""
        filters_list = []
        
        for name, config in self.filter_types.items():
            if config['input_type'] == 'select' and config['options']:
                # Select filter with predefined options
                filter_item = {
                    'id': config['id'],
                    'name': name,
                    'display_name': config['display_name'],
                    'type': 'select',
                    'options': config['options'],
                    'multiple': False
                }
                filters_list.append(filter_item)
                
            elif config['input_type'] == 'checkbox':
                # Boolean filter
                filter_item = {
                    'id': config['id'],
                    'name': name,
                    'display_name': config['display_name'],
                    'type': 'checkbox',
                    'options': ['true', 'false']
                }
                filters_list.append(filter_item)
                
            elif config['input_type'] == 'range':
                # Range filter
                # Try to get min/max values from existing data
                values = [float(v) for v in config['values'] if self._is_number(v)]
                min_val = min(values) if values else 0
                max_val = max(values) if values else 100
                
                filter_item = {
                    'id': config['id'],
                    'name': name,
                    'display_name': config['display_name'],
                    'type': 'range',
                    'min': min_val,
                    'max': max_val,
                    'step': 1
                }
                filters_list.append(filter_item)
                
            elif config['input_type'] == 'text' or config['input_type'] == 'number':
                # Text/number filter
                filter_item = {
                    'id': config['id'],
                    'name': name,
                    'display_name': config['display_name'],
                    'type': 'text' if config['input_type'] == 'text' else 'number'
                }
                filters_list.append(filter_item)
        
        # Group by category if possible
        return self._group_filters(filters_list)
    
    def _is_number(self, value: str) -> bool:
        """Check if string can be converted to number"""
        try:
            float(value)
            return True
        except:
            return False
    
    def _group_filters(self, filters: List[Dict]) -> List[Dict]:
        """Group filters by category based on name"""
        categories = {
            'property_info': {
                'name': 'Informasi Properti',
                'icon': 'bi-house',
                'filters': []
            },
            'building_materials': {
                'name': 'Material Bangunan',
                'icon': 'bi-bricks',
                'filters': []
            },
            'rooms_facilities': {
                'name': 'Kamar & Fasilitas',
                'icon': 'bi-door-closed',
                'filters': []
            },
            'technical_specs': {
                'name': 'Spesifikasi Teknis',
                'icon': 'bi-tools',
                'filters': []
            }
        }
        
        # Categorize filters based on keywords in name
        for filter_item in filters:
            name = filter_item['name'].lower()
            display_name = filter_item['display_name'].lower()
            
            # Check categories
            if any(keyword in name or keyword in display_name 
                   for keyword in ['tipe', 'ukuran', 'luas', 'jenis']):
                categories['property_info']['filters'].append(filter_item)
            elif any(keyword in name or keyword in display_name 
                     for keyword in ['material', 'lantai', 'dinding', 'atap', 'plafon', 'pintu', 'kusen']):
                categories['building_materials']['filters'].append(filter_item)
            elif any(keyword in name or keyword in display_name 
                     for keyword in ['kamar', 'carport', 'kanopi', 'sanitair', 'listrik', 'air']):
                categories['rooms_facilities']['filters'].append(filter_item)
            elif any(keyword in name or keyword in display_name 
                     for keyword in ['pondasi', 'struktur', 'jalan', 'sumber', 'kondisi']):
                categories['technical_specs']['filters'].append(filter_item)
            else:
                categories['property_info']['filters'].append(filter_item)
        
        # Remove empty categories
        result = []
        for cat_key, cat_info in categories.items():
            if cat_info['filters']:
                result.append(cat_info)
        
        return result
    
    def apply_filters_to_query(self, query, filters: Dict) -> Any:
        """Apply filters to SQLAlchemy query"""
        if not filters:
            return query
        
        for filter_name, filter_value in filters.items():
            if filter_value:  # Only apply if value is not empty
                # Get attribute type
                attr_type = AttributeType.query.filter_by(name=filter_name).first()
                if attr_type:
                    # Join with PropertyAttribute
                    query = query.join(PropertyAttribute).filter(
                        PropertyAttribute.attribute_type_id == attr_type.id,
                        PropertyAttribute.value == str(filter_value)
                    )
        
        return query
    
    def generate_filter_query_string(self, filters: Dict) -> str:
        """Generate query string from filters"""
        if not filters:
            return ""
        
        filter_params = []
        for key, value in filters.items():
            if value:
                filter_params.append(f"filter_{key}={value}")
        
        return "&".join(filter_params)
    
    def parse_filter_params(self, request_args) -> Dict:
        """Parse filter parameters from request"""
        filters = {}
        
        for key, value in request_args.items():
            if key.startswith('filter_'):
                filter_name = key[7:]  # Remove 'filter_' prefix
                filters[filter_name] = value
        
        return filters


# Global instance
filter_generator = DynamicFilterGenerator()