# app/routes.py - contoh lengkap tanpa duplikasi
from flask import Blueprint, render_template, request, jsonify, redirect, url_for, flash, json as json_module
from . import db
from .models import Property, AttributeType, PropertyAttribute, SearchSynonym, SearchHistory, ClickHistory, SearchPattern, LearnedSynonym, PropertyPopularity
from .forms import PropertyForm, AttributeTypeForm, EditAttributeTypeForm, create_dynamic_property_form
from .utils.search_engine import SmartSearchEngine
import json

bp = Blueprint('main', __name__)

@bp.route('/')
def index():
  """Home page dengan dashboard"""
  properties_count = Property.query.count()
  attribute_types_count = AttributeType.query.count()
  
  # Get recent properties
  recent_properties = Property.query.order_by(Property.created_at.desc()).limit(5).all()
  
  return render_template('index.html', 
             properties_count=properties_count,
             attribute_types_count=attribute_types_count,
             recent_properties=recent_properties)

@bp.route('/properties')
def list_properties():
  """List semua property"""
  properties = Property.query.order_by(Property.created_at.desc()).all()
  return render_template('properties/list.html', properties=properties)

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
  import json

  # Hapus semua data existing
  db.session.query(PropertyAttribute).delete()
  db.session.query(Property).delete()
  db.session.query(AttributeType).delete()
  db.session.commit()

  # -------------------------
  # Tambah attribute types (bahasa Indonesia)
  # -------------------------
  types = []

  types.append(AttributeType(name='nama_developer', display_name='Nama Developer', input_type='text'))
  types.append(AttributeType(name='tipe_rumah', display_name='Tipe Rumah', input_type='select'))
  types[-1].set_options_list(['36/72', '45/90', '60/120', '54/120'])

  types.append(AttributeType(name='pondasi', display_name='Pondasi', input_type='select'))
  types[-1].set_options_list(['batu kali', 'batu gunung', 'fondasi beton'])

  types.append(AttributeType(name='material_lantai', display_name='Material Lantai', input_type='select'))
  types[-1].set_options_list(['keramik', 'ubin', 'parket', 'marmer'])

  types.append(AttributeType(name='ukuran_lantai', display_name='Ukuran Lantai (cm)', input_type='text'))
  types.append(AttributeType(name='dinding', display_name='Dinding', input_type='select'))
  types[-1].set_options_list(['bata ringan', 'bata merah', 'batako'])

  types.append(AttributeType(name='dinding_dicat', display_name='Dinding Sudah Dicat', input_type='select'))
  types[-1].set_options_list(['ya', 'tidak'])

  types.append(AttributeType(name='rangka_atap', display_name='Rangka Atap', input_type='select'))
  types[-1].set_options_list(['baja ringan', 'kayu'])

  types.append(AttributeType(name='penutup_atap', display_name='Penutup Atap', input_type='select'))
  types[-1].set_options_list(['spandek', 'genteng tanah', 'genteng beton', 'metal'])

  types.append(AttributeType(name='kusen', display_name='Kusen', input_type='select'))
  types[-1].set_options_list(['kayu kls 2', 'aluminium', 'PVC'])

  types.append(AttributeType(name='daun_pintu', display_name='Daun Pintu', input_type='select'))
  types[-1].set_options_list(['double tripleks', 'panel', 'kayu'])

  types.append(AttributeType(name='pintu_km', display_name='Pintu Kamar Mandi', input_type='select'))
  types[-1].set_options_list(['aluminium', 'kayu', 'PVC'])

  types.append(AttributeType(name='rangka_plafon', display_name='Rangka Plafon', input_type='select'))
  types[-1].set_options_list(['hollo', 'besi', 'kayu'])

  types.append(AttributeType(name='plafon', display_name='Plafon', input_type='select'))
  types[-1].set_options_list(['eternit', 'gypsum', 'PVC'])

  types.append(AttributeType(name='sanitair', display_name='Sanitair / Kloset', input_type='select'))
  types[-1].set_options_list(['kloset jongkok', 'kloset duduk', 'separet'])

  types.append(AttributeType(name='sumber_air', display_name='Sumber Air Bersih', input_type='select'))
  types[-1].set_options_list(['sumur', 'sumur bor', 'PDAM', 'sumur got'])

  types.append(AttributeType(name='listrik', display_name='Listrik', input_type='select'))
  types[-1].set_options_list(['PLN 900 W', 'PLN 1300 W', 'PLN 2200 W'])

  types.append(AttributeType(name='kondisi_jalan', display_name='Kondisi Jalan', input_type='select'))
  types[-1].set_options_list(['sirtu', 'aspal', 'beton'])

  types.append(AttributeType(name='jumlah_kamar_tidur', display_name='Jumlah Kamar Tidur', input_type='number'))
  types.append(AttributeType(name='jumlah_kamar_mandi', display_name='Jumlah Kamar Mandi', input_type='number'))

  types.append(AttributeType(name='kapasitas_carport', display_name='Kapasitas Carport (mobil)', input_type='number'))
  types.append(AttributeType(name='jenis_carport', display_name='Jenis Carport', input_type='select'))
  types[-1].set_options_list(['rabat beton', 'paving', 'batu'])

  types.append(AttributeType(name='kanopi', display_name='Kanopi', input_type='select'))
  types[-1].set_options_list(['rangka baja ringan', 'baja holo', 'kayu'])

  types.append(AttributeType(name='struktur', display_name='Struktur Bangunan', input_type='select'))
  types[-1].set_options_list(['beton bertulang', 'baja', 'kayu'])

  # Simpan semua attribute types
  for t in types:
    db.session.add(t)
  db.session.commit()

  # -------------------------
  # Tambah sample properties (lama + baru)
  # -------------------------
  props = []

  # existing 4 (tetap ada)
  props.append(Property(
    name='Jenetallasa Residence - Cluster A',
    location='Jenetallasa, Gowa',
    price=750000000,
    description='Perumahan cluster nyaman dekat akses tol dan pusat kota.',
    photos=json.dumps([
      'https://images.unsplash.com/photo-1572120360610-d971b9d7767c?q=80&w=1470&auto=format&fit=crop&ixlib=rb-4.1.0&ixid=M3wxMjA3fDB8MHxwaG90by1wYWdlfHx8fGVufDB8fHx8fA%3D%3D',
    ])
  ))

  props.append(Property(
    name='Green Park Jenetallasa',
    location='Jenetallasa, Gowa',
    price=1250000000,
    description='Rumah tipe besar dengan taman dan carport luas.',
    photos=json.dumps(['https://images.unsplash.com/photo-1580587771525-78b9dba3b914?q=80&w=1374&auto=format&fit=crop&ixlib=rb-4.1.0&ixid=M3wxMjA3fDB8MHxwaG90by1wYWdlfHx8fGVufDB8fHx8fA%3D%3D'])
  ))

  props.append(Property(
    name='Mawar Residence',
    location='Bontomarannu, Gowa',
    price=560000000,
    description='Rumah ekonomis cocok keluarga kecil, akses sekolah dekat.',
    photos=json.dumps(['https://images.unsplash.com/photo-1588880331179-bc9b93a8cb5e?q=80&w=1470&auto=format&fit=crop&ixlib=rb-4.1.0&ixid=M3wxMjA3fDB8MHxwaG90by1wYWdlfHx8fGVufDB8fHx8fA%3D%3D'])
  ))

  props.append(Property(
    name='Panakkukang View House',
    location='Panakkukang, Makassar',
    price=2100000000,
    description='Rumah premium, pemandangan kota, struktur beton bertulang.',
    photos=json.dumps(['https://images.unsplash.com/photo-1512917774080-9991f1c4c750?q=80&w=1470&auto=format&fit=crop&ixlib=rb-4.1.0&ixid=M3wxMjA3fDB8MHxwaG90by1wYWdlfHx8fGVufDB8fHx8fA%3D%3D'])
  ))

  # ---- Properti tambahan yang diminta ----
  props.append(Property(
    name='Bukit Indah Residence',
    location='Tallo, Makassar',
    price=980000000,
    description='Cluster di dataran tinggi, lingkungan hijau dan akses perumahan terencana.',
    photos=json.dumps(['https://images.unsplash.com/photo-1434082033009-b81d41d32e1c?q=80&w=1470&auto=format&fit=crop&ixlib=rb-4.1.0&ixid=M3wxMjA3fDB8MHxwaG90by1wYWdlfHx8fGVufDB8fHx8fA%3D%3D'])
  ))

  props.append(Property(
    name='Cendana Hills',
    location='Sungguminasa, Gowa',
    price=660000000,
    description='Perumahan keluarga menengah, dekat pasar dan sekolah.',
    photos=json.dumps(['https://images.unsplash.com/photo-1570129477492-45c003edd2be?q=80&w=1470&auto=format&fit=crop&ixlib=rb-4.1.0&ixid=M3wxMjA3fDB8MHxwaG90by1wYWdlfHx8fGVufDB8fHx8fA%3D%3D'])
  ))

  props.append(Property(
    name='Permata Regency',
    location='Biringkanaya, Makassar',
    price=1450000000,
    description='Rumah modern minimalis, keamanan 24 jam dan fasilitas taman bermain.',
    photos=json.dumps(['https://images.unsplash.com/photo-1568605114967-8130f3a36994?q=80&w=1470&auto=format&fit=crop&ixlib=rb-4.1.0&ixid=M3wxMjA3fDB8MHxwaG90by1wYWdlfHx8fGVufDB8fHx8fA%3D%3D'])
  ))

  props.append(Property(
    name='Sudirman Studio House',
    location='Sudirman, Makassar',
    price=420000000,
    description='Rumah tipe studio cocok untuk pasangan muda atau investasi sewa.',
    photos=json.dumps(['https://images.unsplash.com/photo-1583608205776-bfd35f0d9f83?q=80&w=1470&auto=format&fit=crop&ixlib=rb-4.1.0&ixid=M3wxMjA3fDB8MHxwaG90by1wYWdlfHx8fGVufDB8fHx8fA%3D%3D'])
  ))

  # tambahkan lebih banyak jika mau
  for p in props:
    db.session.add(p)
  db.session.commit()

  # -------------------------
  # Tambah PropertyAttributes (nilai disesuaikan)
  # -------------------------
  at_map = {t.name: t.id for t in db.session.query(AttributeType).all()}

  attrs = []

  # Property 1 (Cluster A) - contoh nilai
  p1 = props[0]
  attrs += [
    PropertyAttribute(property_id=p1.id, attribute_type_id=at_map['nama_developer'], value='PT. Anugrah Pratama Gowa'),
    PropertyAttribute(property_id=p1.id, attribute_type_id=at_map['tipe_rumah'], value='36/72'),
    PropertyAttribute(property_id=p1.id, attribute_type_id=at_map['pondasi'], value='batu kali'),
    PropertyAttribute(property_id=p1.id, attribute_type_id=at_map['material_lantai'], value='keramik'),
    PropertyAttribute(property_id=p1.id, attribute_type_id=at_map['ukuran_lantai'], value='40x40'),
    PropertyAttribute(property_id=p1.id, attribute_type_id=at_map['dinding'], value='bata ringan'),
    PropertyAttribute(property_id=p1.id, attribute_type_id=at_map['dinding_dicat'], value='ya'),
    PropertyAttribute(property_id=p1.id, attribute_type_id=at_map['rangka_atap'], value='baja ringan'),
    PropertyAttribute(property_id=p1.id, attribute_type_id=at_map['penutup_atap'], value='spandek'),
    PropertyAttribute(property_id=p1.id, attribute_type_id=at_map['kusen'], value='kayu kls 2'),
    PropertyAttribute(property_id=p1.id, attribute_type_id=at_map['daun_pintu'], value='double tripleks'),
    PropertyAttribute(property_id=p1.id, attribute_type_id=at_map['pintu_km'], value='aluminium'),
    PropertyAttribute(property_id=p1.id, attribute_type_id=at_map['rangka_plafon'], value='hollo'),
    PropertyAttribute(property_id=p1.id, attribute_type_id=at_map['plafon'], value='eternit'),
    PropertyAttribute(property_id=p1.id, attribute_type_id=at_map['sanitair'], value='kloset jongkok'),
    PropertyAttribute(property_id=p1.id, attribute_type_id=at_map['sumber_air'], value='sumur got'),
    PropertyAttribute(property_id=p1.id, attribute_type_id=at_map['listrik'], value='PLN 900 W'),
    PropertyAttribute(property_id=p1.id, attribute_type_id=at_map['kondisi_jalan'], value='sirtu'),
    PropertyAttribute(property_id=p1.id, attribute_type_id=at_map['jumlah_kamar_tidur'], value='2'),
    PropertyAttribute(property_id=p1.id, attribute_type_id=at_map['jumlah_kamar_mandi'], value='1'),
    PropertyAttribute(property_id=p1.id, attribute_type_id=at_map['kapasitas_carport'], value='2'),
    PropertyAttribute(property_id=p1.id, attribute_type_id=at_map['jenis_carport'], value='rabat beton'),
    PropertyAttribute(property_id=p1.id, attribute_type_id=at_map['kanopi'], value='rangka baja ringan'),
    PropertyAttribute(property_id=p1.id, attribute_type_id=at_map['struktur'], value='beton bertulang'),
  ]

  # Property 2 (Green Park)
  p2 = props[1]
  attrs += [
    PropertyAttribute(property_id=p2.id, attribute_type_id=at_map['nama_developer'], value='PT. Cahaya Properti'),
    PropertyAttribute(property_id=p2.id, attribute_type_id=at_map['tipe_rumah'], value='54/120'),
    PropertyAttribute(property_id=p2.id, attribute_type_id=at_map['pondasi'], value='fondasi beton'),
    PropertyAttribute(property_id=p2.id, attribute_type_id=at_map['material_lantai'], value='marmer'),
    PropertyAttribute(property_id=p2.id, attribute_type_id=at_map['ukuran_lantai'], value='60x60'),
    PropertyAttribute(property_id=p2.id, attribute_type_id=at_map['dinding'], value='bata ringan'),
    PropertyAttribute(property_id=p2.id, attribute_type_id=at_map['dinding_dicat'], value='ya'),
    PropertyAttribute(property_id=p2.id, attribute_type_id=at_map['rangka_atap'], value='baja ringan'),
    PropertyAttribute(property_id=p2.id, attribute_type_id=at_map['penutup_atap'], value='genteng beton'),
    PropertyAttribute(property_id=p2.id, attribute_type_id=at_map['kusen'], value='aluminium'),
    PropertyAttribute(property_id=p2.id, attribute_type_id=at_map['daun_pintu'], value='panel'),
    PropertyAttribute(property_id=p2.id, attribute_type_id=at_map['pintu_km'], value='PVC'),
    PropertyAttribute(property_id=p2.id, attribute_type_id=at_map['rangka_plafon'], value='besi'),
    PropertyAttribute(property_id=p2.id, attribute_type_id=at_map['plafon'], value='gypsum'),
    PropertyAttribute(property_id=p2.id, attribute_type_id=at_map['sanitair'], value='kloset duduk'),
    PropertyAttribute(property_id=p2.id, attribute_type_id=at_map['sumber_air'], value='PDAM'),
    PropertyAttribute(property_id=p2.id, attribute_type_id=at_map['listrik'], value='PLN 2200 W'),
    PropertyAttribute(property_id=p2.id, attribute_type_id=at_map['kondisi_jalan'], value='beton'),
    PropertyAttribute(property_id=p2.id, attribute_type_id=at_map['jumlah_kamar_tidur'], value='4'),
    PropertyAttribute(property_id=p2.id, attribute_type_id=at_map['jumlah_kamar_mandi'], value='3'),
    PropertyAttribute(property_id=p2.id, attribute_type_id=at_map['kapasitas_carport'], value='2'),
    PropertyAttribute(property_id=p2.id, attribute_type_id=at_map['jenis_carport'], value='paving'),
    PropertyAttribute(property_id=p2.id, attribute_type_id=at_map['kanopi'], value='rangka baja ringan'),
    PropertyAttribute(property_id=p2.id, attribute_type_id=at_map['struktur'], value='beton bertulang'),
  ]

  # Property 3 (Mawar Residence)
  p3 = props[2]
  attrs += [
    PropertyAttribute(property_id=p3.id, attribute_type_id=at_map['nama_developer'], value='PT. Mawar Properti'),
    PropertyAttribute(property_id=p3.id, attribute_type_id=at_map['tipe_rumah'], value='36/72'),
    PropertyAttribute(property_id=p3.id, attribute_type_id=at_map['pondasi'], value='batu gunung'),
    PropertyAttribute(property_id=p3.id, attribute_type_id=at_map['material_lantai'], value='keramik'),
    PropertyAttribute(property_id=p3.id, attribute_type_id=at_map['ukuran_lantai'], value='40x40'),
    PropertyAttribute(property_id=p3.id, attribute_type_id=at_map['dinding'], value='bata merah'),
    PropertyAttribute(property_id=p3.id, attribute_type_id=at_map['dinding_dicat'], value='tidak'),
    PropertyAttribute(property_id=p3.id, attribute_type_id=at_map['rangka_atap'], value='kayu'),
    PropertyAttribute(property_id=p3.id, attribute_type_id=at_map['penutup_atap'], value='genteng tanah'),
    PropertyAttribute(property_id=p3.id, attribute_type_id=at_map['kusen'], value='kayu kls 2'),
    PropertyAttribute(property_id=p3.id, attribute_type_id=at_map['daun_pintu'], value='kayu'),
    PropertyAttribute(property_id=p3.id, attribute_type_id=at_map['pintu_km'], value='kayu'),
    PropertyAttribute(property_id=p3.id, attribute_type_id=at_map['rangka_plafon'], value='kayu'),
    PropertyAttribute(property_id=p3.id, attribute_type_id=at_map['plafon'], value='eternit'),
    PropertyAttribute(property_id=p3.id, attribute_type_id=at_map['sanitair'], value='kloset jongkok'),
    PropertyAttribute(property_id=p3.id, attribute_type_id=at_map['sumber_air'], value='sumur'),
    PropertyAttribute(property_id=p3.id, attribute_type_id=at_map['listrik'], value='PLN 900 W'),
    PropertyAttribute(property_id=p3.id, attribute_type_id=at_map['kondisi_jalan'], value='sirtu'),
    PropertyAttribute(property_id=p3.id, attribute_type_id=at_map['jumlah_kamar_tidur'], value='2'),
    PropertyAttribute(property_id=p3.id, attribute_type_id=at_map['jumlah_kamar_mandi'], value='1'),
    PropertyAttribute(property_id=p3.id, attribute_type_id=at_map['kapasitas_carport'], value='1'),
    PropertyAttribute(property_id=p3.id, attribute_type_id=at_map['jenis_carport'], value='batu'),
    PropertyAttribute(property_id=p3.id, attribute_type_id=at_map['kanopi'], value='kayu'),
    PropertyAttribute(property_id=p3.id, attribute_type_id=at_map['struktur'], value='beton bertulang'),
  ]

  # Property 4 (Panakkukang View) - premium
  p4 = props[3]
  attrs += [
    PropertyAttribute(property_id=p4.id, attribute_type_id=at_map['nama_developer'], value='PT. Elite Developer'),
    PropertyAttribute(property_id=p4.id, attribute_type_id=at_map['tipe_rumah'], value='60/120'),
    PropertyAttribute(property_id=p4.id, attribute_type_id=at_map['pondasi'], value='fondasi beton'),
    PropertyAttribute(property_id=p4.id, attribute_type_id=at_map['material_lantai'], value='marmer'),
    PropertyAttribute(property_id=p4.id, attribute_type_id=at_map['ukuran_lantai'], value='80x80'),
    PropertyAttribute(property_id=p4.id, attribute_type_id=at_map['dinding'], value='bata ringan'),
    PropertyAttribute(property_id=p4.id, attribute_type_id=at_map['dinding_dicat'], value='ya'),
    PropertyAttribute(property_id=p4.id, attribute_type_id=at_map['rangka_atap'], value='baja ringan'),
    PropertyAttribute(property_id=p4.id, attribute_type_id=at_map['penutup_atap'], value='metal'),
    PropertyAttribute(property_id=p4.id, attribute_type_id=at_map['kusen'], value='aluminium'),
    PropertyAttribute(property_id=p4.id, attribute_type_id=at_map['daun_pintu'], value='panel'),
    PropertyAttribute(property_id=p4.id, attribute_type_id=at_map['pintu_km'], value='PVC'),
    PropertyAttribute(property_id=p4.id, attribute_type_id=at_map['rangka_plafon'], value='hollo'),
    PropertyAttribute(property_id=p4.id, attribute_type_id=at_map['plafon'], value='gypsum'),
    PropertyAttribute(property_id=p4.id, attribute_type_id=at_map['sanitair'], value='kloset duduk'),
    PropertyAttribute(property_id=p4.id, attribute_type_id=at_map['sumber_air'], value='PDAM'),
    PropertyAttribute(property_id=p4.id, attribute_type_id=at_map['listrik'], value='PLN 2200 W'),
    PropertyAttribute(property_id=p4.id, attribute_type_id=at_map['kondisi_jalan'], value='aspal'),
    PropertyAttribute(property_id=p4.id, attribute_type_id=at_map['jumlah_kamar_tidur'], value='5'),
    PropertyAttribute(property_id=p4.id, attribute_type_id=at_map['jumlah_kamar_mandi'], value='4'),
    PropertyAttribute(property_id=p4.id, attribute_type_id=at_map['kapasitas_carport'], value='3'),
    PropertyAttribute(property_id=p4.id, attribute_type_id=at_map['jenis_carport'], value='rabat beton'),
    PropertyAttribute(property_id=p4.id, attribute_type_id=at_map['kanopi'], value='rangka baja ringan'),
    PropertyAttribute(property_id=p4.id, attribute_type_id=at_map['struktur'], value='beton bertulang'),
  ]

  # --------- Attributes untuk properti tambahan ----------
  # Property 5 (Bukit Indah Residence)
  p5 = props[4]
  attrs += [
    PropertyAttribute(property_id=p5.id, attribute_type_id=at_map['nama_developer'], value='PT. Bukit Sejahtera'),
    PropertyAttribute(property_id=p5.id, attribute_type_id=at_map['tipe_rumah'], value='45/90'),
    PropertyAttribute(property_id=p5.id, attribute_type_id=at_map['pondasi'], value='batu kali'),
    PropertyAttribute(property_id=p5.id, attribute_type_id=at_map['material_lantai'], value='parket'),
    PropertyAttribute(property_id=p5.id, attribute_type_id=at_map['ukuran_lantai'], value='50x50'),
    PropertyAttribute(property_id=p5.id, attribute_type_id=at_map['dinding'], value='bata ringan'),
    PropertyAttribute(property_id=p5.id, attribute_type_id=at_map['dinding_dicat'], value='ya'),
    PropertyAttribute(property_id=p5.id, attribute_type_id=at_map['rangka_atap'], value='baja ringan'),
    PropertyAttribute(property_id=p5.id, attribute_type_id=at_map['penutup_atap'], value='genteng beton'),
    PropertyAttribute(property_id=p5.id, attribute_type_id=at_map['kusen'], value='aluminium'),
    PropertyAttribute(property_id=p5.id, attribute_type_id=at_map['daun_pintu'], value='panel'),
    PropertyAttribute(property_id=p5.id, attribute_type_id=at_map['pintu_km'], value='PVC'),
    PropertyAttribute(property_id=p5.id, attribute_type_id=at_map['rangka_plafon'], value='besi'),
    PropertyAttribute(property_id=p5.id, attribute_type_id=at_map['plafon'], value='gypsum'),
    PropertyAttribute(property_id=p5.id, attribute_type_id=at_map['sanitair'], value='kloset duduk'),
    PropertyAttribute(property_id=p5.id, attribute_type_id=at_map['sumber_air'], value='sumur bor'),
    PropertyAttribute(property_id=p5.id, attribute_type_id=at_map['listrik'], value='PLN 1300 W'),
    PropertyAttribute(property_id=p5.id, attribute_type_id=at_map['kondisi_jalan'], value='aspal'),
    PropertyAttribute(property_id=p5.id, attribute_type_id=at_map['jumlah_kamar_tidur'], value='3'),
    PropertyAttribute(property_id=p5.id, attribute_type_id=at_map['jumlah_kamar_mandi'], value='2'),
    PropertyAttribute(property_id=p5.id, attribute_type_id=at_map['kapasitas_carport'], value='2'),
    PropertyAttribute(property_id=p5.id, attribute_type_id=at_map['jenis_carport'], value='paving'),
    PropertyAttribute(property_id=p5.id, attribute_type_id=at_map['kanopi'], value='rangka baja ringan'),
    PropertyAttribute(property_id=p5.id, attribute_type_id=at_map['struktur'], value='beton bertulang'),
  ]

  # Property 6 (Cendana Hills)
  p6 = props[5]
  attrs += [
    PropertyAttribute(property_id=p6.id, attribute_type_id=at_map['nama_developer'], value='PT. Cendana Properti'),
    PropertyAttribute(property_id=p6.id, attribute_type_id=at_map['tipe_rumah'], value='36/72'),
    PropertyAttribute(property_id=p6.id, attribute_type_id=at_map['pondasi'], value='batu gunung'),
    PropertyAttribute(property_id=p6.id, attribute_type_id=at_map['material_lantai'], value='keramik'),
    PropertyAttribute(property_id=p6.id, attribute_type_id=at_map['ukuran_lantai'], value='40x40'),
    PropertyAttribute(property_id=p6.id, attribute_type_id=at_map['dinding'], value='bata merah'),
    PropertyAttribute(property_id=p6.id, attribute_type_id=at_map['dinding_dicat'], value='tidak'),
    PropertyAttribute(property_id=p6.id, attribute_type_id=at_map['rangka_atap'], value='kayu'),
    PropertyAttribute(property_id=p6.id, attribute_type_id=at_map['penutup_atap'], value='genteng tanah'),
    PropertyAttribute(property_id=p6.id, attribute_type_id=at_map['kusen'], value='kayu kls 2'),
    PropertyAttribute(property_id=p6.id, attribute_type_id=at_map['daun_pintu'], value='kayu'),
    PropertyAttribute(property_id=p6.id, attribute_type_id=at_map['pintu_km'], value='kayu'),
    PropertyAttribute(property_id=p6.id, attribute_type_id=at_map['rangka_plafon'], value='kayu'),
    PropertyAttribute(property_id=p6.id, attribute_type_id=at_map['plafon'], value='eternit'),
    PropertyAttribute(property_id=p6.id, attribute_type_id=at_map['sanitair'], value='kloset jongkok'),
    PropertyAttribute(property_id=p6.id, attribute_type_id=at_map['sumber_air'], value='sumur'),
    PropertyAttribute(property_id=p6.id, attribute_type_id=at_map['listrik'], value='PLN 900 W'),
    PropertyAttribute(property_id=p6.id, attribute_type_id=at_map['kondisi_jalan'], value='sirtu'),
    PropertyAttribute(property_id=p6.id, attribute_type_id=at_map['jumlah_kamar_tidur'], value='2'),
    PropertyAttribute(property_id=p6.id, attribute_type_id=at_map['jumlah_kamar_mandi'], value='1'),
    PropertyAttribute(property_id=p6.id, attribute_type_id=at_map['kapasitas_carport'], value='1'),
    PropertyAttribute(property_id=p6.id, attribute_type_id=at_map['jenis_carport'], value='batu'),
    PropertyAttribute(property_id=p6.id, attribute_type_id=at_map['kanopi'], value='kayu'),
    PropertyAttribute(property_id=p6.id, attribute_type_id=at_map['struktur'], value='beton bertulang'),
  ]

  # Property 7 (Permata Regency)
  p7 = props[6]
  attrs += [
    PropertyAttribute(property_id=p7.id, attribute_type_id=at_map['nama_developer'], value='PT. Permata Nusantara'),
    PropertyAttribute(property_id=p7.id, attribute_type_id=at_map['tipe_rumah'], value='54/120'),
    PropertyAttribute(property_id=p7.id, attribute_type_id=at_map['pondasi'], value='fondasi beton'),
    PropertyAttribute(property_id=p7.id, attribute_type_id=at_map['material_lantai'], value='marmer'),
    PropertyAttribute(property_id=p7.id, attribute_type_id=at_map['ukuran_lantai'], value='70x70'),
    PropertyAttribute(property_id=p7.id, attribute_type_id=at_map['dinding'], value='bata ringan'),
    PropertyAttribute(property_id=p7.id, attribute_type_id=at_map['dinding_dicat'], value='ya'),
    PropertyAttribute(property_id=p7.id, attribute_type_id=at_map['rangka_atap'], value='baja ringan'),
    PropertyAttribute(property_id=p7.id, attribute_type_id=at_map['penutup_atap'], value='metal'),
    PropertyAttribute(property_id=p7.id, attribute_type_id=at_map['kusen'], value='aluminium'),
    PropertyAttribute(property_id=p7.id, attribute_type_id=at_map['daun_pintu'], value='panel'),
    PropertyAttribute(property_id=p7.id, attribute_type_id=at_map['pintu_km'], value='PVC'),
    PropertyAttribute(property_id=p7.id, attribute_type_id=at_map['rangka_plafon'], value='hollo'),
    PropertyAttribute(property_id=p7.id, attribute_type_id=at_map['plafon'], value='gypsum'),
    PropertyAttribute(property_id=p7.id, attribute_type_id=at_map['sanitair'], value='kloset duduk'),
    PropertyAttribute(property_id=p7.id, attribute_type_id=at_map['sumber_air'], value='PDAM'),
    PropertyAttribute(property_id=p7.id, attribute_type_id=at_map['listrik'], value='PLN 2200 W'),
    PropertyAttribute(property_id=p7.id, attribute_type_id=at_map['kondisi_jalan'], value='aspal'),
    PropertyAttribute(property_id=p7.id, attribute_type_id=at_map['jumlah_kamar_tidur'], value='4'),
    PropertyAttribute(property_id=p7.id, attribute_type_id=at_map['jumlah_kamar_mandi'], value='3'),
    PropertyAttribute(property_id=p7.id, attribute_type_id=at_map['kapasitas_carport'], value='2'),
    PropertyAttribute(property_id=p7.id, attribute_type_id=at_map['jenis_carport'], value='rabat beton'),
    PropertyAttribute(property_id=p7.id, attribute_type_id=at_map['kanopi'], value='rangka baja ringan'),
    PropertyAttribute(property_id=p7.id, attribute_type_id=at_map['struktur'], value='beton bertulang'),
  ]

  # Property 8 (Sudirman Studio House)
  p8 = props[7]
  attrs += [
    PropertyAttribute(property_id=p8.id, attribute_type_id=at_map['nama_developer'], value='PT. Studio Properti'),
    PropertyAttribute(property_id=p8.id, attribute_type_id=at_map['tipe_rumah'], value='36/72'),
    PropertyAttribute(property_id=p8.id, attribute_type_id=at_map['pondasi'], value='batu kali'),
    PropertyAttribute(property_id=p8.id, attribute_type_id=at_map['material_lantai'], value='ubin'),
    PropertyAttribute(property_id=p8.id, attribute_type_id=at_map['ukuran_lantai'], value='30x30'),
    PropertyAttribute(property_id=p8.id, attribute_type_id=at_map['dinding'], value='batako'),
    PropertyAttribute(property_id=p8.id, attribute_type_id=at_map['dinding_dicat'], value='ya'),
    PropertyAttribute(property_id=p8.id, attribute_type_id=at_map['rangka_atap'], value='kayu'),
    PropertyAttribute(property_id=p8.id, attribute_type_id=at_map['penutup_atap'], value='spandek'),
    PropertyAttribute(property_id=p8.id, attribute_type_id=at_map['kusen'], value='PVC'),
    PropertyAttribute(property_id=p8.id, attribute_type_id=at_map['daun_pintu'], value='double tripleks'),
    PropertyAttribute(property_id=p8.id, attribute_type_id=at_map['pintu_km'], value='aluminium'),
    PropertyAttribute(property_id=p8.id, attribute_type_id=at_map['rangka_plafon'], value='besi'),
    PropertyAttribute(property_id=p8.id, attribute_type_id=at_map['plafon'], value='PVC'),
    PropertyAttribute(property_id=p8.id, attribute_type_id=at_map['sanitair'], value='kloset jongkok'),
    PropertyAttribute(property_id=p8.id, attribute_type_id=at_map['sumber_air'], value='sumur'),
    PropertyAttribute(property_id=p8.id, attribute_type_id=at_map['listrik'], value='PLN 900 W'),
    PropertyAttribute(property_id=p8.id, attribute_type_id=at_map['kondisi_jalan'], value='aspal'),
    PropertyAttribute(property_id=p8.id, attribute_type_id=at_map['jumlah_kamar_tidur'], value='1'),
    PropertyAttribute(property_id=p8.id, attribute_type_id=at_map['jumlah_kamar_mandi'], value='1'),
    PropertyAttribute(property_id=p8.id, attribute_type_id=at_map['kapasitas_carport'], value='0'),
    PropertyAttribute(property_id=p8.id, attribute_type_id=at_map['jenis_carport'], value='-'),
    PropertyAttribute(property_id=p8.id, attribute_type_id=at_map['kanopi'], value='-'),
    PropertyAttribute(property_id=p8.id, attribute_type_id=at_map['struktur'], value='beton bertulang'),
  ]

  # Simpan semua attributes
  db.session.add_all(attrs)
  db.session.commit()

  return jsonify({'message': 'Sample data (perumahan + atribut lengkap) added successfully!'})

  

@bp.route('/properties/add', methods=['GET', 'POST'])
def add_property():
  """Tambah property baru"""
  attribute_types = AttributeType.query.all()
  
  # Create dynamic form based on attribute types
  DynamicForm = create_dynamic_property_form(attribute_types)
  form = DynamicForm()
  
  if form.validate_on_submit():
    try:
      # Handle photo URLs
      photos_str = form.photos.data or ''
      photos_list = [url.strip() for url in photos_str.split(',') if url.strip()]
      
      # Create new property
      new_property = Property(
        name=form.name.data,
        location=form.location.data,
        price=float(form.price.data),
        description=form.description.data,
        photos=json_module.dumps(photos_list)
      )
      
      db.session.add(new_property)
      db.session.commit()
      
      # Save dynamic attributes
      for attr_type in attribute_types:
        field_name = f"attr_{attr_type.name}"
        if hasattr(form, field_name):
          field = getattr(form, field_name)
          
          if attr_type.input_type == 'checkbox':
            value = 'true' if field.data else 'false'
          else:
            value = str(field.data) if field.data else ''
          
          if value:
            prop_attr = PropertyAttribute(
              property_id=new_property.id,
              attribute_type_id=attr_type.id,
              value=value
            )
            db.session.add(prop_attr)
      
      db.session.commit()
      flash('Property berhasil ditambahkan!', 'success')
      return redirect(url_for('main.property_detail', id=new_property.id))
      
    except Exception as e:
      db.session.rollback()
      flash(f'Error: {str(e)}', 'danger')
  
  return render_template('properties/add.html', form=form, attribute_types=attribute_types)


@bp.route('/properties/<int:id>')
def property_detail(id):
    """Detail property dengan tracking dari search"""
    property = Property.query.get_or_404(id)
    
    # Convert photos dari JSON
    photos_list = []
    if property.photos:
        try:
            photos_list = json_module.loads(property.photos)
        except:
            photos_list = []
    
    # Cek jika datang dari search
    from_search = request.args.get('from_search', 'false') == 'true'
    search_query = request.args.get('search_query', '')
    
    return render_template('properties/detail.html', 
                         property=property, 
                         photos_list=photos_list,
                         from_search=from_search,
                         search_query=search_query)

@bp.route('/properties/<int:id>/edit', methods=['GET', 'POST'])
def edit_property(id):
  """Edit property"""
  property = Property.query.get_or_404(id)
  attribute_types = AttributeType.query.all()
  
  # Get existing attribute values
  existing_attrs = {}
  for attr in property.attributes:
    existing_attrs[attr.attribute_type.name] = attr.value
  
  # Get photos as string for form
  photos_str = ""
  if property.photos:
    try:
      photos_list = json_module.loads(property.photos)
      photos_str = ", ".join(photos_list)
    except:
      photos_str = property.photos
  
  # Create dynamic form based on attribute types
  DynamicForm = create_dynamic_property_form(attribute_types)
  
  if request.method == 'GET':
    # Pre-populate form with current data
    form = DynamicForm(
      name=property.name,
      location=property.location,
      price=property.price,
      description=property.description or "",
      photos=photos_str
    )
    
    # Set existing attribute values
    for attr_type in attribute_types:
      field_name = f"attr_{attr_type.name}"
      if hasattr(form, field_name) and attr_type.name in existing_attrs:
        field = getattr(form, field_name)
        
        if attr_type.input_type == 'checkbox':
          field.data = existing_attrs[attr_type.name] == 'true'
        elif attr_type.input_type == 'range':
          try:
            field.data = int(existing_attrs[attr_type.name])
          except:
            field.data = 5
        else:
          field.data = existing_attrs[attr_type.name]
  else:
    form = DynamicForm()
  
  if form.validate_on_submit():
    try:
      # Update basic property info
      property.name = form.name.data
      property.location = form.location.data
      property.price = float(form.price.data)
      property.description = form.description.data
      
      # Handle photo URLs - store as JSON string
      photos_str = form.photos.data or ''
      photos_list = [url.strip() for url in photos_str.split(',') if url.strip()]
      property.photos = json_module.dumps(photos_list)
      
      # Update dynamic attributes
      for attr_type in attribute_types:
        field_name = f"attr_{attr_type.name}"
        if hasattr(form, field_name):
          field = getattr(form, field_name)
          
          if attr_type.input_type == 'checkbox':
            value = 'true' if field.data else 'false'
          else:
            value = str(field.data) if field.data else ''
          
          # Find existing attribute
          prop_attr = PropertyAttribute.query.filter_by(
            property_id=property.id,
            attribute_type_id=attr_type.id
          ).first()
          
          if value:
            if prop_attr:
              prop_attr.value = value
            else:
              prop_attr = PropertyAttribute(
                property_id=property.id,
                attribute_type_id=attr_type.id,
                value=value
              )
              db.session.add(prop_attr)
          elif prop_attr:
            db.session.delete(prop_attr)
      
      db.session.commit()
      flash('Property berhasil diperbarui!', 'success')
      return redirect(url_for('main.property_detail', id=property.id))
      
    except Exception as e:
      db.session.rollback()
      flash(f'Error: {str(e)}', 'danger')
  
  return render_template('properties/edit.html', 
             form=form, 
             property=property, 
             attribute_types=attribute_types,
             existing_attrs=existing_attrs)


@bp.route('/properties/<int:id>/delete')
def delete_property(id):
  """Hapus property"""
  try:
    property = Property.query.get_or_404(id)
    
    # Delete associated attributes first
    PropertyAttribute.query.filter_by(property_id=id).delete()
    
    # Delete property
    db.session.delete(property)
    db.session.commit()
    
    flash('Property berhasil dihapus!', 'success')
  except Exception as e:
    db.session.rollback()
    flash(f'Error: {str(e)}', 'danger')
  
  return redirect(url_for('main.list_properties'))


@bp.route('/attribute-types')
def manage_attribute_types():
  """Kelola attribute types"""
  attribute_types = AttributeType.query.all()
  return render_template('attributes/manage.html', attribute_types=attribute_types)

# Helper function to load photos as list in all properties
@bp.context_processor
def utility_processor():
  def get_photos_list(photos_json):
    """Helper untuk template: convert photos JSON to list"""
    if not photos_json:
      return []
    try:
      return json_module.loads(photos_json)
    except:
      return []
  return dict(get_photos_list=get_photos_list)


@bp.route('/attribute-types/add', methods=['POST'])
def add_attribute_type():
  """Tambah attribute type baru"""
  try:
    name = request.form.get('name', '').strip().lower().replace(' ', '_')
    display_name = request.form.get('display_name', '').strip()
    input_type = request.form.get('input_type', 'select')
    options_str = request.form.get('options', '')
    
    # Validate
    if not name or not display_name:
      flash('Nama filter harus diisi!', 'danger')
      return redirect(url_for('main.manage_attribute_types'))
    
    # Auto-generate name if not provided
    if not name:
      name = display_name.lower().replace(' ', '_').replace('/', '_')
    
    # Check if name already exists
    existing = AttributeType.query.filter_by(name=name).first()
    if existing:
      flash(f'Filter "{name}" sudah ada!', 'danger')
      return redirect(url_for('main.manage_attribute_types'))
    
    # Create new attribute type
    new_attr_type = AttributeType(
      name=name,
      display_name=display_name,
      input_type=input_type
    )
    
    # Set options for select type
    if input_type == 'select' and options_str:
      options_list = [opt.strip() for opt in options_str.split(',') if opt.strip()]
      new_attr_type.set_options_list(options_list)
    
    db.session.add(new_attr_type)
    db.session.commit()
    
    flash(f'Filter "{display_name}" berhasil ditambahkan!', 'success')
    
  except Exception as e:
    db.session.rollback()
    flash(f'Error: {str(e)}', 'danger')
  
  return redirect(url_for('main.manage_attribute_types'))

@bp.route('/attribute-types/<int:id>/delete')
def delete_attribute_type(id):
  """Hapus attribute type"""
  try:
    attr_type = AttributeType.query.get_or_404(id)
    
    # Delete associated property attributes first
    PropertyAttribute.query.filter_by(attribute_type_id=id).delete()
    
    # Delete attribute type
    db.session.delete(attr_type)
    db.session.commit()
    
    flash(f'Filter "{attr_type.display_name}" berhasil dihapus!', 'success')
  except Exception as e:
    db.session.rollback()
    flash(f'Error: {str(e)}', 'danger')
  
  return redirect(url_for('main.manage_attribute_types')) 

@bp.route('/attribute-types/<int:id>/edit', methods=['GET', 'POST'])
def edit_attribute_type(id):
  """Edit attribute type"""
  attr_type = AttributeType.query.get_or_404(id)
  
  # Count how many properties use this attribute
  usage_count = PropertyAttribute.query.filter_by(attribute_type_id=id).count()
  
  form = EditAttributeTypeForm()
  
  if request.method == 'GET':
    # Pre-populate form
    form.display_name.data = attr_type.display_name
    form.input_type.data = attr_type.input_type
    
    # Convert options list to comma-separated string
    if attr_type.input_type == 'select' and attr_type.options:
      try:
        options_list = json_module.loads(attr_type.options)
        form.options.data = ', '.join(options_list)
      except:
        form.options.data = ''
  
  if form.validate_on_submit():
    try:
      # Update attribute type
      attr_type.display_name = form.display_name.data
      attr_type.input_type = form.input_type.data
      
      # Handle options for select type
      if form.input_type.data == 'select' and form.options.data:
        options_list = [opt.strip() for opt in form.options.data.split(',') if opt.strip()]
        attr_type.set_options_list(options_list)
      else:
        attr_type.options = '[]'
      
      db.session.commit()
      flash(f'Filter "{attr_type.display_name}" berhasil diperbarui!', 'success')
      return redirect(url_for('main.manage_attribute_types'))
      
    except Exception as e:
      db.session.rollback()
      flash(f'Error: {str(e)}', 'danger')
  
  return render_template('attributes/edit.html', 
             form=form, 
             attr_type=attr_type, 
             usage_count=usage_count)

@bp.route('/attribute-types/<int:id>/json')
def get_attribute_type_json(id):
  """API endpoint untuk mendapatkan data attribute type dalam JSON"""
  attr_type = AttributeType.query.get_or_404(id)
  
  return jsonify({
    'id': attr_type.id,
    'name': attr_type.name,
    'display_name': attr_type.display_name,
    'input_type': attr_type.input_type,
    'options': attr_type.get_options_list(),
    'created_at': attr_type.created_at.isoformat() if attr_type.created_at else None
  })

@bp.route('/attribute-types/advanced')
def advanced_attribute_types():
  """Halaman advanced untuk attribute types"""
  attribute_types = AttributeType.query.all()
  
  # Hitung penggunaan setiap attribute type
  usage_stats = []
  for attr_type in attribute_types:
    count = PropertyAttribute.query.filter_by(attribute_type_id=attr_type.id).count()
    usage_stats.append({
      'id': attr_type.id,
      'name': attr_type.display_name,
      'count': count,
      'percentage': (count / max(Property.query.count(), 1)) * 100
    })
  
  return render_template('attributes/advanced.html', 
             attribute_types=attribute_types,
             usage_stats=usage_stats)
  
  
@bp.route('/search')
def search_property():
    """Halaman search utama dengan AI"""
    return render_template('search/search.html')

@bp.route('/search/results', methods=['GET'])
def search_results():
    """Halaman hasil pencarian"""
    query = request.args.get('q', '')
    page = request.args.get('page', 1, type=int)
    per_page = 20
    
    if query:
        # Gunakan search engine
        engine = SmartSearchEngine()
        search_result = engine.search(query)
        
        # Debug: print structure untuk melihat apa yang dikembalikan
        print("Search result structure:", search_result.keys() if isinstance(search_result, dict) else "Not a dict")
        
        # Pastikan search_result memiliki struktur yang benar
        if not search_result.get('success', False):
            # Jika search gagal, tampilkan error
            return render_template('search/results.html',
                                 query=query,
                                 results=[],
                                 search_result=search_result,
                                 page=page,
                                 total_pages=1)
        
        # Pagination manual
        results = search_result.get('results', [])
        scored_results = search_result.get('scored_results', [])
        
        start_idx = (page - 1) * per_page
        end_idx = start_idx + per_page
        paginated_results = results[start_idx:end_idx]
        
        # Pastikan kita memiliki parsed_query dalam struktur yang benar
        parsed_query = search_result.get('parsed_query', {})
        
        return render_template('search/results.html',
                             query=query,
                             results=paginated_results,
                             search_result={
                                 'success': search_result.get('success', False),
                                 'parsed_query': parsed_query,
                                 'total_results': len(results),
                                 'search_time_ms': search_result.get('search_time_ms', 0),
                                 'scored_results': scored_results,
                                 'error': search_result.get('error', None),
                                 'suggestions': search_result.get('suggestions', {})
                             },
                             page=page,
                             total_pages=max(1, (len(results) + per_page - 1) // per_page))
    
    return redirect(url_for('main.search_property'))

@bp.route('/api/search/suggest', methods=['GET'])
def search_suggestions():
    """API endpoint untuk autocomplete suggestions"""
    query = request.args.get('q', '')
    
    if len(query) >= 2:  # Minimal 2 karakter
        engine = SmartSearchEngine()
        suggestions = engine.get_search_suggestions(query)
        
        return jsonify({
            'query': query,
            'suggestions': suggestions
        })
    
    return jsonify({'query': query, 'suggestions': []})

@bp.route('/api/search/debug', methods=['GET'])
def search_debug():
    """Debug endpoint untuk melihat parsing query"""
    query = request.args.get('q', '')
    
    if query:
        engine = SmartSearchEngine()
        parsed = engine.parse_natural_language(query)
        
        return jsonify(parsed)
    
    return jsonify({'error': 'No query provided'})

# app/routes.py - TAMBAHKAN ENDPOINTS UNTUK LEARNING

@bp.route('/api/search/click', methods=['POST'])
def record_search_click():
    """API endpoint untuk mencatat klik pada properti dari hasil search"""
    try:
        data = request.json
        query = data.get('query', '')
        property_id = data.get('property_id', 0)
        
        if not query or not property_id:
            return jsonify({
                'success': False,
                'error': 'Missing query or property_id'
            }), 400
        
        search_engine = SmartSearchEngine()
        success = search_engine.record_click(query, property_id)
        
        return jsonify({
            'success': success,
            'message': 'Click recorded successfully' if success else 'Failed to record click'
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@bp.route('/api/search/learning/stats')
def get_learning_stats():
    """API endpoint untuk melihat statistik pembelajaran"""
    try:
        # Hitung total clicks
        total_clicks = ClickHistory.query.count()
        
        # Hitung total search patterns
        total_patterns = SearchPattern.query.count()
        
        # Pattern terpopuler
        popular_patterns = SearchPattern.query.order_by(
            SearchPattern.usage_count.desc()
        ).limit(5).all()
        
        # Properti terpopuler
        popular_properties = PropertyPopularity.query.order_by(
            PropertyPopularity.total_clicks.desc()
        ).limit(5).all()
        
        # Sinonim yang dipelajari
        learned_synonyms = LearnedSynonym.query.order_by(
            LearnedSynonym.confidence.desc()
        ).limit(10).all()
        
        return jsonify({
            'success': True,
            'stats': {
                'total_clicks': total_clicks,
                'total_patterns': total_patterns,
                'popular_patterns': [
                    {
                        'pattern_key': p.pattern_key,
                        'usage_count': p.usage_count,
                        'click_count': len(p.get_clicked_properties())
                    }
                    for p in popular_patterns
                ],
                'popular_properties': [
                    {
                        'property_id': p.property_id,
                        'total_clicks': p.total_clicks,
                        'ctr': p.click_through_rate
                    }
                    for p in popular_properties
                ],
                'learned_synonyms': [
                    {
                        'original': s.original_word,
                        'synonym': s.synonym_word,
                        'confidence': s.confidence,
                        'source': s.source
                    }
                    for s in learned_synonyms
                ]
            }
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@bp.route('/api/search/learning/clear', methods=['POST'])
def clear_learning_data():
    """API endpoint untuk menghapus data pembelajaran (debug only)"""
    try:
        # Hanya untuk development
        ClickHistory.query.delete()
        SearchPattern.query.delete()
        LearnedSynonym.query.delete()
        PropertyPopularity.query.delete()
        
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'All learning data cleared'
        })
        
    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@bp.route('/test/search')
def test_search_debug():
    """Debug endpoint untuk testing"""
    from app.utils.search_engine import SmartSearchEngine
    
    query = request.args.get('q', 'rumah aman dan bersih')
    engine = SmartSearchEngine()
    
    # Parse saja
    parsed = engine.parse_natural_language(query)
    
    # Search
    result = engine.search(query)
    
    return jsonify({
        'query': query,
        'parsed_query': parsed,
        'search_result': {
            'total_results': result.get('total_results', 0),
            'success': result.get('success', False),
            'error': result.get('error', None)
        }
    })

@bp.route('/admin/learning')
def learning_monitor():
    """Halaman monitor untuk learning system"""
    from .utils.search_engine import SmartSearchEngine
    engine = SmartSearchEngine()
    stats = engine.get_learning_stats()
    
    return render_template('admin/learning.html', stats=stats)