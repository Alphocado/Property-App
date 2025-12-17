# app/forms.py
from flask_wtf import FlaskForm
from wtforms import StringField, FloatField, TextAreaField, SelectField, FieldList, FormField
from wtforms.validators import DataRequired, Optional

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