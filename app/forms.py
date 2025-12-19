# app/forms.py
from flask_wtf import FlaskForm
from wtforms import StringField, FloatField, TextAreaField, SelectField, BooleanField, IntegerField
from wtforms.validators import DataRequired, Optional, NumberRange  
import json

class PropertyForm(FlaskForm):
  name = StringField('Nama Property', validators=[DataRequired()])
  location = StringField('Lokasi', validators=[DataRequired()])
  price = FloatField('Harga (Rp)', validators=[DataRequired()])
  description = TextAreaField('Deskripsi')
  photos = StringField('Foto (URL, pisahkan dengan koma)')

class AttributeTypeForm(FlaskForm):
  name = StringField('Nama Atribut (internal)', validators=[DataRequired()])
  display_name = StringField('Nama Tampilan', validators=[DataRequired()])
  input_type = SelectField('Tipe Input', 
               choices=[('select', 'Dropdown'), 
                  ('checkbox', 'Checkbox'), 
                  ('range', 'Range/Slider'),
                  ('text', 'Text')],
               default='select')
  options = StringField('Options (pisahkan dengan koma untuk tipe select)')

# Dynamic form helper
# app/forms.py - versi sederhana
def create_dynamic_property_form(attribute_types):
    """Membuat form dinamis berdasarkan attribute types yang ada"""
    class DynamicPropertyForm(PropertyForm):
        pass
    
    for attr_type in attribute_types:
        field_name = f"attr_{attr_type.name}"
        
        if attr_type.input_type == 'select':
            options = json.loads(attr_type.options) if attr_type.options else []
            choices = [(opt, opt) for opt in options]
            setattr(DynamicPropertyForm, field_name, 
                   SelectField(attr_type.display_name, choices=choices, validators=[Optional()]))
        
        elif attr_type.input_type == 'checkbox':
            setattr(DynamicPropertyForm, field_name, 
                   BooleanField(attr_type.display_name, validators=[Optional()]))
        
        elif attr_type.input_type == 'range':
            setattr(DynamicPropertyForm, field_name, 
                   IntegerField(attr_type.display_name, validators=[Optional()]))
        
        else:  # text
            setattr(DynamicPropertyForm, field_name, 
                   StringField(attr_type.display_name, validators=[Optional()]))
    
    return DynamicPropertyForm

# app/forms.py - tambah class baru
class EditAttributeTypeForm(FlaskForm):
  display_name = StringField('Nama Tampilan', validators=[DataRequired()])
  input_type = SelectField('Tipe Input', 
               choices=[('select', 'Dropdown'), 
                  ('checkbox', 'Checkbox'), 
                  ('range', 'Range/Slider'),
                  ('text', 'Text')],
               default='select')
  options = StringField('Options (pisahkan dengan koma untuk tipe select)')
  
# app/forms.py - update create_dynamic_property_form function
def create_dynamic_property_form(attribute_types):
  """Membuat form dinamis berdasarkan attribute types yang ada"""
  class DynamicPropertyForm(PropertyForm):
    pass
  
  for attr_type in attribute_types:
    field_name = f"attr_{attr_type.name}"
    
    if attr_type.input_type == 'select':
      options = json.loads(attr_type.options) if attr_type.options else []
      choices = [(opt, opt) for opt in options]
      setattr(DynamicPropertyForm, field_name, 
           SelectField(attr_type.display_name, choices=choices, validators=[Optional()]))
    
    elif attr_type.input_type == 'checkbox':
      setattr(DynamicPropertyForm, field_name, 
           BooleanField(attr_type.display_name, validators=[Optional()], default=False))
    
    elif attr_type.input_type == 'range':
      # Gunakan IntegerField dengan validasi range
      setattr(DynamicPropertyForm, field_name, 
           IntegerField(attr_type.display_name, 
                validators=[Optional(), NumberRange(min=0, max=10)],
                default=5,
                description="Skala 0-10 (0 terendah, 10 tertinggi)"))
    
    else:  # text
      setattr(DynamicPropertyForm, field_name, 
           StringField(attr_type.display_name, validators=[Optional()]))
  
  return DynamicPropertyForm