from flask import Flask, request, jsonify
from flask_cors import CORS
from models import mongo_db, PricingRecord
import pandas as pd
import io
import datetime
from bson import ObjectId

app = Flask(__name__)

# Enable CORS for the Angular frontend
CORS(app)

@app.route('/api/upload', methods=['POST'])
def upload_csv():
    """Upload and process CSV file with pricing data"""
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
            records_created = 0
            records_updated = 0
            
            # Process each row in CSV
            for _, row in df.iterrows():
                store_id = str(row.get('Store ID', '')).strip()
                sku = str(row.get('SKU', '')).strip()
                
                if not store_id or not sku:
                    continue  # Skip invalid rows
                    
                product_name = str(row.get('Product Name', ''))
                
                try:
                    price = float(row.get('Price', 0.0))
                except (ValueError, TypeError):
                    price = 0.0
                    
                date_str = str(row.get('Date', ''))
                try:
                    # Attempt to parse date, fallback to now if invalid
                    record_date = datetime.datetime.strptime(date_str, '%Y-%m-%d').date().isoformat()
                except ValueError:
                    record_date = datetime.datetime.now().date().isoformat()
                
                # Create pricing record and save (upsert pattern)
                record = PricingRecord(
                    store_id=store_id,
                    sku=sku,
                    product_name=product_name,
                    price=price,
                    date=record_date
                )
                
                # Check if record exists
                existing = PricingRecord.find_one_by_store_sku(store_id, sku)
                if existing:
                    # Update existing
                    result = mongo_db.pricing_records.update_one(
                        {'store_id': store_id, 'sku': sku},
                        {'$set': record.to_dict()}
                    )
                    if result.modified_count > 0:
                        records_updated += 1
                else:
                    # Insert new
                    mongo_db.pricing_records.insert_one(record.to_dict())
                    records_created += 1
            
            return jsonify({
                'message': 'File processed successfully',
                'created': records_created,
                'updated': records_updated
            }), 200
            
        except Exception as e:
            return jsonify({'error': f'Failed to process file: {str(e)}'}), 500
            
    return jsonify({'error': 'Invalid file format. Must be a .csv file'}), 400

@app.route('/api/pricing', methods=['GET'])
def get_pricing():
    """Get pricing records with filtering and pagination"""
    # Pagination
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('limit', 50, type=int)
    
    # Search parameters
    store_id = request.args.get('store_id', '').strip()
    sku = request.args.get('sku', '').strip()
    product_name = request.args.get('product_name', '').strip()
    
    # Build MongoDB filter
    filter_dict = {}
    
    if store_id:
        filter_dict['store_id'] = store_id
    if sku:
        filter_dict['sku'] = {'$regex': sku, '$options': 'i'}  # Case-insensitive partial match
    if product_name:
        filter_dict['product_name'] = {'$regex': product_name, '$options': 'i'}  # Case-insensitive
    
    try:
        # Count total records matching filter
        total = mongo_db.pricing_records.count_documents(filter_dict)
        
        # Calculate pagination
        skip = (page - 1) * per_page
        pages = (total + per_page - 1) // per_page
        
        # Fetch paginated results, sorted by date descending
        cursor = mongo_db.pricing_records.find(filter_dict)\
            .sort('date', -1)\
            .skip(skip)\
            .limit(per_page)
        
        # Format response
        data = []
        for doc in cursor:
            data.append({
                'id': str(doc['_id']),
                'store_id': doc.get('store_id'),
                'sku': doc.get('sku'),
                'product_name': doc.get('product_name'),
                'price': doc.get('price'),
                'date': doc.get('date')
            })
        
        return jsonify({
            'data': data,
            'total': total,
            'pages': pages,
            'current_page': page
        })
    
    except Exception as e:
        return jsonify({'error': f'Failed to retrieve records: {str(e)}'}), 500

@app.route('/api/pricing/<record_id>', methods=['PUT'])
def update_pricing(record_id):
    """Update a specific pricing record"""
    try:
        # Convert string ID to MongoDB ObjectId
        obj_id = ObjectId(record_id)
    except:
        return jsonify({'error': 'Invalid record ID'}), 400
    
    data = request.json
    
    if not data:
        return jsonify({'error': 'No data provided'}), 400
    
    try:
        # Build update dict with only provided fields
        update_dict = {}
        
        if 'store_id' in data:
            update_dict['store_id'] = str(data['store_id']).strip()
        if 'sku' in data:
            update_dict['sku'] = str(data['sku']).strip()
        if 'product_name' in data:
            update_dict['product_name'] = str(data['product_name'])
        if 'price' in data:
            update_dict['price'] = float(data['price'])
        if 'date' in data:
            # Validate date format
            try:
                datetime.datetime.strptime(data['date'], '%Y-%m-%d')
                update_dict['date'] = data['date']
            except ValueError:
                return jsonify({'error': 'Invalid date format. Use YYYY-MM-DD'}), 400
        
        # Update the document
        result = mongo_db.pricing_records.update_one(
            {'_id': obj_id},
            {'$set': update_dict}
        )
        
        if result.matched_count == 0:
            return jsonify({'error': 'Record not found'}), 404
        
        # Fetch the updated document
        updated_doc = mongo_db.pricing_records.find_one({'_id': obj_id})
        
        return jsonify({
            'message': 'Record updated successfully',
            'record': {
                'id': str(updated_doc['_id']),
                'store_id': updated_doc.get('store_id'),
                'sku': updated_doc.get('sku'),
                'product_name': updated_doc.get('product_name'),
                'price': updated_doc.get('price'),
                'date': updated_doc.get('date')
            }
        })
    
    except ValueError as e:
        if 'price' in str(e):
            return jsonify({'error': 'Invalid price format'}), 400
        return jsonify({'error': f'Invalid data format: {str(e)}'}), 400
    except Exception as e:
        return jsonify({'error': f'Failed to update record: {str(e)}'}), 500

if __name__ == '__main__':
    app.run(debug=True, port=5000)

