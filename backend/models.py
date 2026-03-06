from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()

class PricingRecord(db.Model):
    __tablename__ = 'pricing_records'
    
    id = db.Column(db.Integer, primary_key=True)
    store_id = db.Column(db.String(50), nullable=False, index=True)
    sku = db.Column(db.String(100), nullable=False, index=True)
    product_name = db.Column(db.String(255), nullable=True)
    price = db.Column(db.Float, nullable=False)
    date = db.Column(db.Date, nullable=False, default=datetime.utcnow().date)
    
    # Constraint to ensure a store only has one price per SKU to allow upserts
    __table_args__ = (
        db.UniqueConstraint('store_id', 'sku', name='uq_store_sku'),
    )
    
    def __repr__(self):
        return f'<PricingRecord Store:{self.store_id} SKU:{self.sku} Price:{self.price}>'
