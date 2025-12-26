# app/routes.py - contoh lengkap tanpa duplikasi
from flask import Blueprint, render_template, request, jsonify, redirect, url_for, flash, json as json_module
from . import db
from .models import Property, AttributeType, PropertyAttribute, SearchSynonym, SearchHistory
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
  """Detail property"""
  property = Property.query.get_or_404(id)
  
  # Convert photos from JSON string to list for template
  photos_list = []
  if property.photos:
    try:
      photos_list = json_module.loads(property.photos)
    except:
      photos_list = []
  
  return render_template('properties/detail.html', 
             property=property, 
             photos_list=photos_list)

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
        search_engine = SmartSearchEngine()
        search_result = search_engine.search(query)
        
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
        search_engine = SmartSearchEngine()
        suggestions = search_engine.get_search_suggestions(query)
        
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
        search_engine = SmartSearchEngine()
        parsed = search_engine.parse_natural_language(query)
        
        return jsonify(parsed)
    
    return jsonify({'error': 'No query provided'})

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