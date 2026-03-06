from pymongo import MongoClient
from pymongo.errors import ServerSelectionTimeoutError, PyMongoError
from datetime import datetime
from bson import ObjectId
import sys

class MongoDatabase:
    def __init__(self, connection_string='mongodb://localhost:27017/retail_pricing'):
        try:
            self.client = MongoClient(connection_string, serverSelectionTimeoutMS=5000)
            # Test the connection
            self.client.server_info()
            self.db = self.client['retail_pricing']
            self.pricing_records = self.db['pricing_records']
            
            # Create indexes for efficient queries
            self.pricing_records.create_index('store_id')
            self.pricing_records.create_index('sku')
            self.pricing_records.create_index([('store_id', 1), ('sku', 1)])
            
            print("✓ MongoDB connection successful!")
        except ServerSelectionTimeoutError:
            print("\n❌ ERROR: Cannot connect to MongoDB!")
            print("MongoDB is not running on localhost:27017")
            print("\nTo fix this:")
            print("  1. Install MongoDB from: https://www.mongodb.com/try/download/community")
            print("  2. Start MongoDB:")
            print("     - Windows: mongod or search 'Services' and start 'MongoDB'")
            print("     - macOS: brew services start mongodb-community")
            print("     - Linux: sudo systemctl start mongod")
            print("  3. Then run: python app.py")
            sys.exit(1)
        except Exception as e:
            print(f"\n❌ ERROR connecting to MongoDB: {e}")
            sys.exit(1)

# Global database instance
mongo_db = MongoDatabase()

class PricingRecord:
    """Wrapper class to handle pricing records with MongoDB"""
    
    def __init__(self, store_id, sku, product_name=None, price=None, date=None, _id=None):
        self.id = _id  # MongoDB ObjectId
        self.store_id = store_id
        self.sku = sku
        self.product_name = product_name
        self.price = price
        self.date = date or datetime.utcnow().date().isoformat()
    
    def to_dict(self):
        return {
            'store_id': self.store_id,
            'sku': self.sku,
            'product_name': self.product_name,
            'price': self.price,
            'date': self.date
        }
    
    @staticmethod
    def from_dict(doc):
        if doc is None:
            return None
        record = PricingRecord(
            store_id=doc.get('store_id'),
            sku=doc.get('sku'),
            product_name=doc.get('product_name'),
            price=doc.get('price'),
            date=doc.get('date'),
            _id=str(doc.get('_id'))
        )
        return record
    
    @staticmethod
    def find_by_id(record_id):
        """Find a record by MongoDB ObjectId"""
        try:
            doc = mongo_db.pricing_records.find_one({'_id': ObjectId(record_id)})
            return PricingRecord.from_dict(doc)
        except:
            return None
    
    @staticmethod
    def find_one_by_store_sku(store_id, sku):
        """Find a record by store_id and sku combination"""
        doc = mongo_db.pricing_records.find_one({
            'store_id': store_id,
            'sku': sku
        })
        return PricingRecord.from_dict(doc)
    
    def save(self):
        """Insert or update a record in MongoDB"""
        data = self.to_dict()
        
        # Upsert pattern: update if exists, insert if not
        existing = PricingRecord.find_one_by_store_sku(self.store_id, self.sku)
        
        if existing:
            # Update existing document
            result = mongo_db.pricing_records.update_one(
                {
                    'store_id': self.store_id,
                    'sku': self.sku
                },
                {'$set': data}
            )
            return result.matched_count > 0
        else:
            # Insert new document
            result = mongo_db.pricing_records.insert_one(data)
            self.id = str(result.inserted_id)
            return True
    
    def update(self, **kwargs):
        """Update fields of an existing record"""
        if not self.id:
            return False
        
        update_data = {k: v for k, v in kwargs.items() if v is not None}
        
        try:
            result = mongo_db.pricing_records.update_one(
                {'_id': ObjectId(self.id)},
                {'$set': update_data}
            )
            
            # Update local attributes
            for key, value in update_data.items():
                setattr(self, key, value)
            
            return result.modified_count > 0
        except:
            return False
    
    def __repr__(self):
        return f'<PricingRecord Store:{self.store_id} SKU:{self.sku} Price:{self.price}>'
