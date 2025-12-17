# app/routes.py
from flask import Blueprint, render_template, request, jsonify
from . import db
from .models import Property, AttributeType, PropertyAttribute
import json

bp = Blueprint('main', __name__)

@bp.route('/')
def index():
    return render_template('index.html')

@bp.route('/api/properties', methods=['GET'])
def get_properties():
    properties = Property.query.all()
    return jsonify([p.to_dict() for p in properties])

@bp.route('/api/properties', methods=['POST'])
def create_property():
    data = request.json
    
    # Buat property baru
    new_property = Property(
        name=data.get('name'),
        location=data.get('location'),
        price=data.get('price'),
        description=data.get('description', ''),
        photos=json.dumps(data.get('photos', []))
    )
    
    db.session.add(new_property)
    db.session.commit()
    
    # Tambahkan atribut jika ada
    attributes = data.get('attributes', {})
    for attr_name, attr_value in attributes.items():
        attr_type = AttributeType.query.filter_by(name=attr_name).first()
        if attr_type:
            prop_attr = PropertyAttribute(
                property_id=new_property.id,
                attribute_type_id=attr_type.id,
                value=str(attr_value)
            )
            db.session.add(prop_attr)
    
    db.session.commit()
    return jsonify(new_property.to_dict()), 201

@bp.route('/api/attribute-types', methods=['GET'])
def get_attribute_types():
    types = AttributeType.query.all()
    result = []
    for t in types:
        result.append({
            'id': t.id,
            'name': t.name,
            'display_name': t.display_name,
            'input_type': t.input_type,
            'options': t.get_options_list()
        })
    return jsonify(result)

@bp.route('/api/attribute-types', methods=['POST'])
def create_attribute_type():
    data = request.json
    
    # Convert options list to JSON string
    options_list = data.get('options', [])
    
    new_type = AttributeType(
        name=data.get('name'),
        display_name=data.get('display_name', data.get('name')),
        input_type=data.get('input_type', 'select')
    )
    new_type.set_options_list(options_list)
    
    db.session.add(new_type)
    db.session.commit()
    
    return jsonify({
        'id': new_type.id,
        'name': new_type.name,
        'display_name': new_type.display_name,
        'input_type': new_type.input_type,
        'options': new_type.get_options_list()
    }), 201

# Route untuk testing
@bp.route('/test/db')
def test_db():
    # Cek apakah tabel ada
    from sqlalchemy import inspect
    inspector = inspect(db.engine)
    tables = inspector.get_table_names()
    
    # Hitung jumlah data
    property_count = Property.query.count()
    attribute_type_count = AttributeType.query.count()
    
    return jsonify({
        'tables': tables,
        'property_count': property_count,
        'attribute_type_count': attribute_type_count
    })

# Route untuk menambahkan sample data
@bp.route('/test/seed')
def seed_data():
    # Hapus semua data existing
    db.session.query(PropertyAttribute).delete()
    db.session.query(Property).delete()
    db.session.query(AttributeType).delete()
    
    # Tambah sample attribute types
    banjir_type = AttributeType(
        name='banjir',
        display_name='Rawan Banjir',
        input_type='select'
    )
    banjir_type.set_options_list(['bebas', 'sedang', 'rawan'])
    
    suara_type = AttributeType(
        name='suara',
        display_name='Tingkat Kebisingan',
        input_type='select'
    )
    suara_type.set_options_list(['tenang', 'sedang', 'berisik'])
    
    db.session.add(banjir_type)
    db.session.add(suara_type)
    db.session.commit()
    
    # Tambah sample properties
    property1 = Property(
        name='Rumah Mewah di Panakkukang',
        location='Panakkukang, Makassar',
        price=1500000000,
        description='Rumah mewah 3 kamar dengan taman luas',
        photos=json.dumps(['https://via.placeholder.com/300x200/FF0000/FFFFFF?text=Rumah+1'])
    )
    
    property2 = Property(
        name='Apartemen BTP Sudirman',
        location='BTP, Makassar',
        price=800000000,
        description='Apartemen 2 kamar dengan view kota',
        photos=json.dumps(['https://via.placeholder.com/300x200/00FF00/FFFFFF?text=Rumah+2'])
    )
    
    db.session.add(property1)
    db.session.add(property2)
    db.session.commit()
    
    # Tambah atribut untuk property1
    attr1 = PropertyAttribute(
        property_id=property1.id,
        attribute_type_id=banjir_type.id,
        value='bebas'
    )
    
    attr2 = PropertyAttribute(
        property_id=property1.id,
        attribute_type_id=suara_type.id,
        value='tenang'
    )
    
    # Atribut untuk property2
    attr3 = PropertyAttribute(
        property_id=property2.id,
        attribute_type_id=banjir_type.id,
        value='sedang'
    )
    
    attr4 = PropertyAttribute(
        property_id=property2.id,
        attribute_type_id=suara_type.id,
        value='berisik'
    )
    
    db.session.add_all([attr1, attr2, attr3, attr4])
    db.session.commit()
    
    return jsonify({'message': 'Sample data added successfully!'})