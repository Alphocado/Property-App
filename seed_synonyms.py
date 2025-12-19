# Buat script seed_synonyms.py
from app import create_app
from app.models import db, SearchSynonym, AttributeType

app = create_app()

with app.app_context():
    # Hapus data lama
    SearchSynonym.query.delete()
    
    # Dapatkan attribute types
    banjir_type = AttributeType.query.filter_by(name='banjir').first()
    suara_type = AttributeType.query.filter_by(name='suara').first()
    
    # Tambah sinonim untuk banjir
    if banjir_type:
        banjir_synonyms = [
            ('banjir', banjir_type.id, None, 'contains'),
            ('air', banjir_type.id, None, 'synonym'),
            ('genangan', banjir_type.id, None, 'synonym'),
            ('kebanjiran', banjir_type.id, None, 'synonym'),
            ('tidak banjir', banjir_type.id, 'bebas', 'negation'),
            ('aman banjir', banjir_type.id, 'bebas', 'synonym'),
            ('rawan banjir', banjir_type.id, 'rawan', 'exact'),
        ]
        
        for keyword, attr_id, mapped_value, match_type in banjir_synonyms:
            synonym = SearchSynonym(
                keyword=keyword,
                attribute_type_id=attr_id,
                mapped_value=mapped_value,
                match_type=match_type
            )
            db.session.add(synonym)
    
    # Tambah sinonim untuk suara
    if suara_type:
        suara_synonyms = [
            ('tenang', suara_type.id, 'tenang', 'exact'),
            ('sepi', suara_type.id, 'tenang', 'synonym'),
            ('sunyi', suara_type.id, 'tenang', 'synonym'),
            ('berisik', suara_type.id, 'berisik', 'exact'),
            ('bising', suara_type.id, 'berisik', 'synonym'),
            ('ramai', suara_type.id, 'berisik', 'synonym'),
        ]
        
        for keyword, attr_id, mapped_value, match_type in suara_synonyms:
            synonym = SearchSynonym(
                keyword=keyword,
                attribute_type_id=attr_id,
                mapped_value=mapped_value,
                match_type=match_type
            )
            db.session.add(synonym)
    
    db.session.commit()
    print("Sinonim berhasil ditambahkan!")