import json as json_module

def photos_to_list(photos_json):
    """Convert photos JSON string to list"""
    if not photos_json:
        return []
    try:
        return json_module.loads(photos_json)
    except:
        return []

def list_to_photos(photos_list):
    """Convert photos list to JSON string"""
    return json_module.dumps(photos_list)

# app/utils/helpers.py (tambah fungsi baru)
def categorize_filters(attribute_types):
    """Kategorikan filter berdasarkan jenisnya"""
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
    
    for attr_type in attribute_types:
        filter_data = {
            'name': attr_type.name,
            'display_name': attr_type.display_name,
            'type': 'select' if attr_type.input_type == 'select' else attr_type.input_type,
            'options': attr_type.get_options_list() if attr_type.input_type == 'select' else []
        }
        
        # Categorize based on name
        name_lower = attr_type.name.lower()
        
        if any(keyword in name_lower for keyword in ['tipe', 'ukuran', 'luas', 'jenis']):
            categories['property_info']['filters'].append(filter_data)
        elif any(keyword in name_lower for keyword in ['material', 'lantai', 'dinding', 'atap', 'plafon', 'pintu', 'kusen']):
            categories['building_materials']['filters'].append(filter_data)
        elif any(keyword in name_lower for keyword in ['kamar', 'carport', 'kanopi', 'sanitair', 'listrik', 'air']):
            categories['rooms_facilities']['filters'].append(filter_data)
        elif any(keyword in name_lower for keyword in ['pondasi', 'struktur', 'jalan', 'sumber', 'kondisi']):
            categories['technical_specs']['filters'].append(filter_data)
        else:
            categories['property_info']['filters'].append(filter_data)
    
    # Remove empty categories
    return [cat for cat in categories.values() if cat['filters']]