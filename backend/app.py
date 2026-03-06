from flask import Flask, request, jsonify
from flask_cors import CORS
from models import db, PricingRecord
import pandas as pd
import io
import datetime

app = Flask(__name__)
# Configure SQLite database
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///pricing.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Enable CORS for the Angular frontend
CORS(app)

# Initialize SQLAlchemy
db.init_app(app)

# Create tables if they don't exist
with app.app_context():
    db.create_all()

@app.route('/api/upload', methods=['POST'])
def upload_csv():
    if 'file' not in request.files:
        return jsonify({'error': 'No file part'}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No selected file'}), 400
        
    if file and file.filename.endswith('.csv'):
        try:
            # Read CSV using pandas
            stream = io.StringIO(file.stream.read().decode("UTF8"), newline=None)
            df = pd.read_csv(stream)
            
            # Expected columns: Store ID, SKU, Product Name, Price, Date
            # Map columns to model fields (handling potential case/space variations)
            # In a real app we'd want more robust validation here
            
            records_created = 0
            records_updated = 0
            
            # Use basic iteration for MVP - for 3000 stores we'd want bulk upserts
            for _, row in df.iterrows():
                # Basic mapping - assumes exact column names from requirements, modify as needed
                # CSV which contain Store ID, SKU, Product Name, Price, Date
                store_id = str(row.get('Store ID', ''))
                sku = str(row.get('SKU', ''))
                
                if not store_id or not sku:
                    continue # Skip invalid rows
                    
                product_name = str(row.get('Product Name', ''))
                
                try:
                    price = float(row.get('Price', 0.0))
                except ValueError:
                    price = 0.0
                    
                date_str = str(row.get('Date', ''))
                try:
                    # Attempt to parse date, fallback to now if invalid
                    record_date = datetime.datetime.strptime(date_str, '%Y-%m-%d').date()
                except ValueError:
                    record_date = datetime.datetime.now().date()
                
                # Check for existing record to update, or create new
                existing = PricingRecord.query.filter_by(store_id=store_id, sku=sku).first()
                if existing:
                    existing.product_name = product_name
                    existing.price = price
                    existing.date = record_date
                    records_updated += 1
                else:
                    new_record = PricingRecord(
                        store_id=store_id,
                        sku=sku,
                        product_name=product_name,
                        price=price,
                        date=record_date
                    )
                    db.session.add(new_record)
                    records_created += 1
            
            db.session.commit()
            
            return jsonify({
                'message': 'File processed successfully',
                'created': records_created,
                'updated': records_updated
            }), 200
            
        except Exception as e:
            db.session.rollback()
            return jsonify({'error': f'Failed to process file: {str(e)}'}), 500
            
    return jsonify({'error': 'Invalid file format. Must be a .csv file'}), 400

@app.route('/api/pricing', methods=['GET'])
def get_pricing():
    # Pagination
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('limit', 50, type=int)
    
    # Search parameters
    store_id = request.args.get('store_id', '')
    sku = request.args.get('sku', '')
    product_name = request.args.get('product_name', '')
    
    # Build query
    query = PricingRecord.query
    
    if store_id:
        query = query.filter(PricingRecord.store_id == store_id)
    if sku:
        query = query.filter(PricingRecord.sku.like(f'%{sku}%'))
    if product_name:
        query = query.filter(PricingRecord.product_name.ilike(f'%{product_name}%'))
        
    # Execute paginated query
    paginated_results = query.order_by(PricingRecord.date.desc()).paginate(page=page, per_page=per_page, error_out=False)
    
    # Format response
    data = [{
        'id': record.id,
        'store_id': record.store_id,
        'sku': record.sku,
        'product_name': record.product_name,
        'price': record.price,
        'date': record.date.isoformat() if record.date else None
    } for record in paginated_results.items]
    
    return jsonify({
        'data': data,
        'total': paginated_results.total,
        'pages': paginated_results.pages,
        'current_page': page
    })

@app.route('/api/pricing/<int:record_id>', methods=['PUT'])
def update_pricing(record_id):
    record = PricingRecord.query.get_or_404(record_id)
    data = request.json
    
    if not data:
        return jsonify({'error': 'No data provided'}), 400
        
    try:
        # Update fields if provided
        if 'store_id' in data: record.store_id = str(data['store_id'])
        if 'sku' in data: record.sku = str(data['sku'])
        if 'product_name' in data: record.product_name = str(data['product_name'])
        if 'price' in data: record.price = float(data['price'])
        if 'date' in data:
            try:
                record.date = datetime.datetime.strptime(data['date'], '%Y-%m-%d').date()
            except ValueError:
                pass # keep existing date if invalid format provided
                
        db.session.commit()
        return jsonify({
            'message': 'Record updated successfully',
            'record': {
                'id': record.id,
                'store_id': record.store_id,
                'sku': record.sku,
                'product_name': record.product_name,
                'price': record.price,
                'date': record.date.isoformat() if record.date else None
            }
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': f'Failed to update record: {str(e)}'}), 500

if __name__ == '__main__':
    app.run(debug=True, port=5000)
