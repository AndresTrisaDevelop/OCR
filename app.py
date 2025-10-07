import os
import uuid
import logging
from flask import Flask, request, render_template, jsonify, send_from_directory
from ocr_processor import process_purchase_order

# Configure the upload folder and allowed extensions
UPLOAD_FOLDER = 'uploads'
ALLOWED_EXTENSIONS = {'pdf'}

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16 MB max upload size

# Ensure the upload folder exists
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

def allowed_file(filename):
    """Check if the file has an allowed extension."""
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route('/')
def index():
    """Render the main page."""
    return render_template('index.html')

@app.route('/preview/<filename>')
def preview_file(filename):
    """Serve the uploaded PDF file for previewing."""
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

@app.route('/upload', methods=['POST'])
def upload_file():
    """Handle file upload and OCR processing."""
    if 'file' not in request.files:
        return jsonify({"error": "No file part in the request"}), 400
    
    file = request.files['file']
    
    if file.filename == '':
        return jsonify({"error": "No file selected"}), 400
        
    if file and allowed_file(file.filename):
        # Generate a unique filename to prevent browser caching issues
        ext = file.filename.rsplit('.', 1)[1].lower()
        filename = f"{uuid.uuid4()}.{ext}"
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        
        try:
            file.save(filepath)
            
            # Process the purchase order
            data = process_purchase_order(filepath)
            
            # Return both the extracted data and the URL for the preview
            return jsonify({
                "data": data,
                "preview_url": f"/preview/{filename}"
            })
            
        except Exception as e:
            return jsonify({"error": f"An error occurred during processing: {str(e)}"}), 500
        finally:
            # Clean up the uploaded file
            if os.path.exists(filepath):
                os.remove(filepath)
    else:
        return jsonify({"error": "Invalid file type. Please upload a PDF."}), 400

@app.route('/submit_order', methods=['POST'])
def submit_order():
    """Receives the final, user-verified order data."""
    order_data = request.json
    if not order_data:
        return jsonify({"error": "No data submitted"}), 400
    
    logging.info(f"Received final order data for PO: {order_data.get('poInfo', {}).get('poNumber')}")
    # In a real application, you would save this to a database.
    # For now, we'll just return a success message with a mock order ID.
    return jsonify({"message": "Order submitted successfully!", "orderId": f"ORD-{uuid.uuid4()}"})

if __name__ == '__main__':
    # Use port 5001 to avoid potential conflicts with other services
    app.run(debug=True, port=5001)