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

# app/models.py - TAMBAHKAN MODELS BARU UNTUK LEARNING

class ClickHistory(db.Model):
    """Mencatat klik user pada properti dari hasil pencarian"""
    __tablename__ = 'click_history'
    
    id = db.Column(db.Integer, primary_key=True)
    query = db.Column(db.String(500), nullable=False)  # Query yang dicari
    property_id = db.Column(db.Integer, db.ForeignKey('property.id'), nullable=False)
    clicked_at = db.Column(db.DateTime, default=datetime.utcnow)
    session_id = db.Column(db.String(100))  # Untuk tracking session (tanpa login)
    
    # Relationship
    property = db.relationship('Property', backref='clicks')
    
    def __repr__(self):
        return f'<ClickHistory {self.query} -> Property {self.property_id}>'


class SearchPattern(db.Model):
    """Pattern pencarian yang dipelajari dari history"""
    __tablename__ = 'search_pattern'
    
    id = db.Column(db.Integer, primary_key=True)
    pattern_key = db.Column(db.String(200), unique=True, nullable=False)  # Normalized query pattern
    original_queries = db.Column(db.Text, default='[]')  # JSON array of original queries
    matched_properties = db.Column(db.Text, default='[]')  # JSON array of property IDs yang cocok
    clicked_properties = db.Column(db.Text, default='[]')  # JSON array of property IDs yang diklik
    click_counts = db.Column(db.Text, default='{}')  # JSON: {property_id: count}
    usage_count = db.Column(db.Integer, default=0)  # Berapa kali pattern ini digunakan
    last_used = db.Column(db.DateTime, default=datetime.utcnow)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def get_original_queries(self):
        """Parse original queries dari JSON"""
        try:
            return json.loads(self.original_queries) if self.original_queries else []
        except:
            return []
    
    def get_matched_properties(self):
        """Parse matched properties dari JSON"""
        try:
            return json.loads(self.matched_properties) if self.matched_properties else []
        except:
            return []
    
    def get_clicked_properties(self):
        """Parse clicked properties dari JSON"""
        try:
            return json.loads(self.clicked_properties) if self.clicked_properties else []
        except:
            return []
    
    def get_click_counts(self):
        """Parse click counts dari JSON"""
        try:
            return json.loads(self.click_counts) if self.click_counts else {}
        except:
            return {}
    
    def add_click(self, property_id: int):
        """Tambah click count untuk property"""
        counts = self.get_click_counts()
        counts[str(property_id)] = counts.get(str(property_id), 0) + 1
        self.click_counts = json.dumps(counts)
        
        # Update clicked properties list
        clicked = self.get_clicked_properties()
        if property_id not in clicked:
            clicked.append(property_id)
            self.clicked_properties = json.dumps(clicked[:100])  # Limit to 100
    
    def __repr__(self):
        return f'<SearchPattern {self.pattern_key} (used {self.usage_count} times)>'


class LearnedSynonym(db.Model):
    """Sinonim yang dipelajari dari pola pencarian"""
    __tablename__ = 'learned_synonym'
    
    id = db.Column(db.Integer, primary_key=True)
    original_word = db.Column(db.String(100), nullable=False)
    synonym_word = db.Column(db.String(100), nullable=False)
    confidence = db.Column(db.Float, default=0.5)  # 0.0-1.0
    source = db.Column(db.String(50))  # 'click_pattern', 'search_pattern', 'manual'
    usage_count = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f'<LearnedSynonym {self.original_word} -> {self.synonym_word} ({self.confidence})>'


class PropertyPopularity(db.Model):
    """Popularitas properti berdasarkan interaksi user"""
    __tablename__ = 'property_popularity'
    
    id = db.Column(db.Integer, primary_key=True)
    property_id = db.Column(db.Integer, db.ForeignKey('property.id'), unique=True, nullable=False)
    total_clicks = db.Column(db.Integer, default=0)
    search_appearances = db.Column(db.Integer, default=0)  # Berapa kali muncul di hasil search
    click_through_rate = db.Column(db.Float, default=0.0)  # CTR = clicks / appearances
    last_interaction = db.Column(db.DateTime, default=datetime.utcnow)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationship
    property = db.relationship('Property', backref='popularity_stats')
    
    def update_ctr(self):
        """Update click-through rate"""
        if self.search_appearances > 0:
            self.click_through_rate = self.total_clicks / self.search_appearances
        else:
            self.click_through_rate = 0.0
    
    def __repr__(self):
        return f'<PropertyPopularity {self.property_id}: {self.total_clicks} clicks, CTR: {self.click_through_rate:.2%}>'