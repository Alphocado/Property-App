"""
DATABASE MODELS FOR AI PROPERTY SEARCH SYSTEM
Author: AI Property Search System
Version: 2.0 - FIXED FOR EXISTING DATABASE
"""

from datetime import datetime
from . import db
import json
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)



class Property(db.Model):
    """Model untuk properti real estate"""
    __tablename__ = 'property'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    location = db.Column(db.String(300), nullable=False)
    price = db.Column(db.Float, nullable=False)
    description = db.Column(db.Text)
    photos = db.Column(db.Text, default='[]')  # JSON string of photo URLs
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    # REMOVED: updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    attributes = db.relationship('PropertyAttribute', backref='property', 
                                lazy=True, cascade='all, delete-orphan')
    
    @property
    def photos_list(self):
        """Get photos as Python list"""
        if self.photos:
            try:
                return json.loads(self.photos)
            except (json.JSONDecodeError, TypeError):
                return []
        return []
    
    def to_dict(self):
        """Convert property to dictionary for JSON serialization"""
        return {
            'id': self.id,
            'name': self.name,
            'location': self.location,
            'price': self.price,
            'description': self.description or '',
            'photos': self.photos_list,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            # REMOVED: 'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
    
    def __repr__(self):
        return f'<Property {self.id}: {self.name}>'


class AttributeType(db.Model):
    """Tipe atribut dinamis yang bisa ditambahkan"""
    __tablename__ = 'attribute_type'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    display_name = db.Column(db.String(100), nullable=False)
    input_type = db.Column(db.String(20), default='select')  # select, text, checkbox, range
    options = db.Column(db.Text, default='[]')  # JSON string for select options
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    # REMOVED: updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    property_attributes = db.relationship('PropertyAttribute', backref='attribute_type', 
                                         lazy=True, cascade='all, delete-orphan')
    
    def get_options_list(self):
        """Convert JSON string to Python list"""
        if self.options:
            try:
                return json.loads(self.options)
            except (json.JSONDecodeError, TypeError):
                return []
        return []
    
    def set_options_list(self, options_list):
        """Convert Python list to JSON string"""
        self.options = json.dumps(options_list)
    
    def to_dict(self):
        """Convert attribute type to dictionary"""
        return {
            'id': self.id,
            'name': self.name,
            'display_name': self.display_name,
            'input_type': self.input_type,
            'options': self.get_options_list(),
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
    
    def __repr__(self):
        return f'<AttributeType {self.id}: {self.name}>'


class PropertyAttribute(db.Model):
    """Nilai atribut untuk setiap properti"""
    __tablename__ = 'property_attribute'
    
    id = db.Column(db.Integer, primary_key=True)
    property_id = db.Column(db.Integer, db.ForeignKey('property.id'), nullable=False)
    attribute_type_id = db.Column(db.Integer, db.ForeignKey('attribute_type.id'), nullable=False)
    value = db.Column(db.String(500))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Unique constraint untuk mencegah duplikasi
    __table_args__ = (
        db.UniqueConstraint('property_id', 'attribute_type_id', name='unique_property_attribute'),
    )
    
    def to_dict(self):
        """Convert to dictionary"""
        return {
            'id': self.id,
            'property_id': self.property_id,
            'attribute_type_id': self.attribute_type_id,
            'value': self.value,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
    
    def __repr__(self):
        return f'<PropertyAttribute {self.id}: {self.attribute_type_id}={self.value}>'


class SearchSynonym(db.Model):
    """Menyimpan sinonim untuk pencarian pintar"""
    __tablename__ = 'search_synonym'
    
    id = db.Column(db.Integer, primary_key=True)
    keyword = db.Column(db.String(100), nullable=False, index=True)
    attribute_type_id = db.Column(db.Integer, db.ForeignKey('attribute_type.id'), nullable=True)
    mapped_value = db.Column(db.String(100))
    match_type = db.Column(db.String(20), default='synonym')
    confidence = db.Column(db.Float, default=1.0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    attribute_type = db.relationship('AttributeType', backref='search_synonyms')
    
    def __repr__(self):
        return f'<SearchSynonym {self.keyword} -> {self.mapped_value}>'


class SearchHistory(db.Model):
    """Menyimpan history pencarian untuk analisis"""
    __tablename__ = 'search_history'
    
    id = db.Column(db.Integer, primary_key=True)
    query = db.Column(db.String(500), nullable=False)
    result_count = db.Column(db.Integer, default=0)
    session_id = db.Column(db.String(100))
    user_id = db.Column(db.Integer, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f'<SearchHistory {self.query[:50]}...>'


class ClickHistory(db.Model):
    """Mencatat klik user pada properti dari hasil pencarian"""
    __tablename__ = 'click_history'
    
    id = db.Column(db.Integer, primary_key=True)
    query = db.Column(db.String(500), nullable=False)
    property_id = db.Column(db.Integer, db.ForeignKey('property.id'), nullable=False)
    session_id = db.Column(db.String(100))
    clicked_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    property = db.relationship('Property', backref='clicks')
    
    def __repr__(self):
        return f'<ClickHistory {self.query[:50]}... -> Property {self.property_id}>'


class SearchPattern(db.Model):
    """Pattern pencarian yang dipelajari dari history"""
    __tablename__ = 'search_pattern'
    
    id = db.Column(db.Integer, primary_key=True)
    pattern_key = db.Column(db.String(200), unique=True, nullable=False)
    original_queries = db.Column(db.Text, default='[]')
    matched_properties = db.Column(db.Text, default='[]')
    clicked_properties = db.Column(db.Text, default='[]')
    click_counts = db.Column(db.Text, default='{}')
    usage_count = db.Column(db.Integer, default=0)
    last_used = db.Column(db.DateTime, default=datetime.utcnow)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def get_original_queries(self):
        """Parse original queries dari JSON"""
        try:
            return json.loads(self.original_queries) if self.original_queries else []
        except (json.JSONDecodeError, TypeError):
            return []
    
    def get_matched_properties(self):
        """Parse matched properties dari JSON"""
        try:
            return json.loads(self.matched_properties) if self.matched_properties else []
        except (json.JSONDecodeError, TypeError):
            return []
    
    def get_clicked_properties(self):
        """Parse clicked properties dari JSON"""
        try:
            return json.loads(self.clicked_properties) if self.clicked_properties else []
        except (json.JSONDecodeError, TypeError):
            return []
    
    def get_click_counts(self):
        """Parse click counts dari JSON"""
        try:
            return json.loads(self.click_counts) if self.click_counts else {}
        except (json.JSONDecodeError, TypeError):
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
            self.clicked_properties = json.dumps(clicked[:100])
    
    def __repr__(self):
        return f'<SearchPattern {self.pattern_key} (used {self.usage_count} times)>'


class LearnedSynonym(db.Model):
    """Sinonim yang dipelajari dari pola pencarian"""
    __tablename__ = 'learned_synonym'
    
    id = db.Column(db.Integer, primary_key=True)
    original_word = db.Column(db.String(100), nullable=False, index=True)
    synonym_word = db.Column(db.String(100), nullable=False)
    confidence = db.Column(db.Float, default=0.5)
    source = db.Column(db.String(50))
    usage_count = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Unique constraint untuk mencegah duplikasi
    __table_args__ = (
        db.UniqueConstraint('original_word', 'synonym_word', name='unique_synonym_pair'),
    )
    
    def __repr__(self):
        return f'<LearnedSynonym {self.original_word} -> {self.synonym_word} ({self.confidence:.2f})>'


class PropertyPopularity(db.Model):
    """Popularitas properti berdasarkan interaksi user"""
    __tablename__ = 'property_popularity'
    
    id = db.Column(db.Integer, primary_key=True)
    property_id = db.Column(db.Integer, db.ForeignKey('property.id'), unique=True, nullable=False)
    total_clicks = db.Column(db.Integer, default=0)
    search_appearances = db.Column(db.Integer, default=0)
    click_through_rate = db.Column(db.Float, default=0.0)
    last_interaction = db.Column(db.DateTime, default=datetime.utcnow)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    property = db.relationship('Property', backref='popularity_stats')
    
    def update_ctr(self):
        """Update click-through rate"""
        if self.search_appearances > 0:
            self.click_through_rate = self.total_clicks / self.search_appearances
        else:
            self.click_through_rate = 0.0
    
    def to_dict(self):
        """Convert to dictionary"""
        return {
            'property_id': self.property_id,
            'total_clicks': self.total_clicks,
            'search_appearances': self.search_appearances,
            'click_through_rate': self.click_through_rate,
            'last_interaction': self.last_interaction.isoformat() if self.last_interaction else None
        }
    
    def __repr__(self):
        return f'<PropertyPopularity {self.property_id}: CTR={self.click_through_rate:.2%}>'