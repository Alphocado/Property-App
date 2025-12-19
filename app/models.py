# app/models.py
from datetime import datetime
from . import db
import json

class Property(db.Model):
  id = db.Column(db.Integer, primary_key=True)
  name = db.Column(db.String(200), nullable=False)
  location = db.Column(db.String(300))
  price = db.Column(db.Float)
  description = db.Column(db.Text)
  photos = db.Column(db.Text, default='[]')  # JSON string of photo URLs
  created_at = db.Column(db.DateTime, default=datetime.utcnow)
  
  # Relasi ke dynamic attributes
  attributes = db.relationship('PropertyAttribute', backref='property', lazy=True, cascade='all, delete-orphan')
  
  def to_dict(self):
    """Convert property to dictionary for easy JSON serialization"""
    return {
      'id': self.id,
      'name': self.name,
      'location': self.location,
      'price': self.price,
      'description': self.description,
      'photos': json.loads(self.photos) if self.photos else [],
      'created_at': self.created_at.isoformat() if self.created_at else None,
      'attributes': {attr.attribute_type.name: attr.value for attr in self.attributes}
    }

  @property
  def photos_list(self):
    """Get photos as Python list"""
    if self.photos:
      try:
        return json.loads(self.photos)
      except:
        return []
    return []
  
  # Update to_dict method
  def to_dict(self):
    """Convert property to dictionary for easy JSON serialization"""
    return {
      'id': self.id,
      'name': self.name,
      'location': self.location,
      'price': self.price,
      'description': self.description,
      'photos': self.photos_list,  # Use photos_list property
      'created_at': self.created_at.isoformat() if self.created_at else None,
      'attributes': {attr.attribute_type.name: attr.value for attr in self.attributes}
    }

class AttributeType(db.Model):
  """Tipe atribut yang bisa ditambahkan dinamis"""
  id = db.Column(db.Integer, primary_key=True)
  name = db.Column(db.String(100), unique=True, nullable=False)  # Contoh: 'banjir', 'suara'
  display_name = db.Column(db.String(100))
  input_type = db.Column(db.String(20), default='select')  # select, checkbox, range
  options = db.Column(db.Text, default='[]')  # JSON string: ['bebas', 'sedang', 'rawan']
  created_at = db.Column(db.DateTime, default=datetime.utcnow)
  
  def get_options_list(self):
    """Convert JSON string to Python list"""
    if self.options:
      try:
        return json.loads(self.options)
      except:
        return []
    return []
  
  def set_options_list(self, options_list):
    """Convert Python list to JSON string"""
    self.options = json.dumps(options_list)

class PropertyAttribute(db.Model):
  """Nilai atribut untuk setiap property"""
  id = db.Column(db.Integer, primary_key=True)
  property_id = db.Column(db.Integer, db.ForeignKey('property.id'))
  attribute_type_id = db.Column(db.Integer, db.ForeignKey('attribute_type.id'))
  value = db.Column(db.String(500))
  
  # Relasi
  attribute_type = db.relationship('AttributeType', backref='property_attributes')
  
  __table_args__ = (
    db.UniqueConstraint('property_id', 'attribute_type_id', name='unique_property_attribute'),
  )

# app/models.py - tambah model baru
class SearchSynonym(db.Model):
    """Menyimpan sinonim dan mapping untuk pencarian pintar"""
    id = db.Column(db.Integer, primary_key=True)
    keyword = db.Column(db.String(100), nullable=False)
    attribute_type_id = db.Column(db.Integer, db.ForeignKey('attribute_type.id'), nullable=True)
    mapped_value = db.Column(db.String(100))
    match_type = db.Column(db.String(20), default='synonym')  # exact, contains, synonym, negation, location, price
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relasi
    attribute_type = db.relationship('AttributeType', backref='search_synonyms')

class SearchHistory(db.Model):
    """Menyimpan history pencarian untuk learning"""
    id = db.Column(db.Integer, primary_key=True)
    query = db.Column(db.String(500))
    user_id = db.Column(db.Integer, nullable=True)  # nanti untuk multi-user
    result_count = db.Column(db.Integer)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)