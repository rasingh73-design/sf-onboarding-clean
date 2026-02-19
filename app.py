import os
import csv
import json
import logging
import traceback
from datetime import datetime
from flask import Flask, render_template, request, jsonify, session
from werkzeug.utils import secure_filename
import pandas as pd
import requests
from requests.auth import HTTPBasicAuth
from threading import Thread, Lock
import xml.etree.ElementTree as ET

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'your-secret-key-change-in-production')

# Get the directory where app.py is located
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
app.config['UPLOAD_FOLDER'] = os.path.join(BASE_DIR, 'uploads')
app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024  # 50MB max file size
app.config['RESOURCES_FOLDER'] = os.path.join(BASE_DIR, 'resources')

# Ensure directories exist
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs(app.config['RESOURCES_FOLDER'], exist_ok=True)
os.makedirs(os.path.join(BASE_DIR, 'logs'), exist_ok=True)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(os.path.join(BASE_DIR, 'logs', f'app_{datetime.now().strftime("%Y%m%d_%H%M%S")}.log')),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Global progress tracking
progress_data = {
    'status': 'idle',
    'current_endpoint': '',
    'total_endpoints': 0,
    'completed': [],
    'in_progress': [],
    'failed': [],
    'stopped_at': None,
    'error_details': [],
    'simulation_urls': []
}
progress_lock = Lock()

# Metadata cache
metadata_cache = {}
metadata_lock = Lock()

ALLOWED_EXTENSIONS = {'xlsx', 'xls'}


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def load_destinations():
    """Load destinations from inventory.txt in resources folder"""
    inventory_path = os.path.join(app.config['RESOURCES_FOLDER'], 'inventory.txt')
    destinations = []
    
    if not os.path.exists(inventory_path):
        logger.error(f"Inventory file not found: {inventory_path}")
        return destinations
    
    try:
        with open(inventory_path, 'r') as f:
            reader = csv.DictReader(f, delimiter='\t')
            for row in reader:
                destinations.append({
                    'company': row.get('SF_COMPANY', ''),
                    'base_url': row.get('SF_BASE_URL', ''),
                    'username': row.get('SF_USERNAME', ''),
                    'password': row.get('SF_PASSWORD', '')
                })
        logger.info(f"Loaded {len(destinations)} destinations from inventory")
    except Exception as e:
        logger.error(f"Error loading destinations: {str(e)}")
    
    return destinations


def load_endpoints_config():
    """Load endpoints configuration from CSV in resources folder"""
    csv_path = os.path.join(app.config['RESOURCES_FOLDER'], 'sf-endpoints.csv')
    endpoints = []
    
    if not os.path.exists(csv_path):
        logger.error(f"Endpoints CSV not found: {csv_path}")
        return endpoints
    
    try:
        with open(csv_path, 'r') as f:
            reader = csv.DictReader(f)
            for row in reader:
                endpoints.append({
                    'description': row.get('Description', ''),
                    'function_name': row.get('Function Name', ''),
                    'parameters': row.get('Parameters', ''),
                    'endpoint': row.get('EndPoints', '')
                })
        logger.info(f"Loaded {len(endpoints)} endpoint configurations")
    except Exception as e:
        logger.error(f"Error loading endpoints config: {str(e)}")
    
    return endpoints


def parse_metadata_xml(xml_content):
    """Parse OData metadata XML to extract entity keys and properties"""
    entity_metadata = {}
    
    try:
        root = ET.fromstring(xml_content)
        
        # Define namespaces
        namespaces = {
            'edmx': 'http://schemas.microsoft.com/ado/2007/06/edmx',
            'edm': 'http://schemas.microsoft.com/ado/2008/09/edm'
        }
        
        # Find all EntityType elements
        for entity_type in root.findall('.//edm:EntityType', namespaces):
            entity_name = entity_type.get('Name')
            keys = []
            properties = []
            
            # Find Key element
            key_element = entity_type.find('edm:Key', namespaces)
            if key_element is not None:
                for prop_ref in key_element.findall('edm:PropertyRef', namespaces):
                    keys.append(prop_ref.get('Name'))
            
            # Find all Property elements
            for prop in entity_type.findall('edm:Property', namespaces):
                prop_name = prop.get('Name')
                if prop_name:
                    properties.append(prop_name)
            
            # Find all NavigationProperty elements (relationships)
            for nav_prop in entity_type.findall('edm:NavigationProperty', namespaces):
                nav_name = nav_prop.get('Name')
                if nav_name:
                    properties.append(nav_name)
            
            if keys or properties:
                entity_metadata[entity_name] = {
                    'keys': keys,
                    'properties': properties
                }
                logger.info(f"Found metadata for {entity_name}: {len(properties)} properties, keys: {keys}")
        
    except Exception as e:
        logger.error(f"Error parsing metadata XML: {str(e)}")
    
    return entity_metadata


def load_local_metadata():
    """Load metadata from local resources folder"""
    metadata_path = os.path.join(app.config['RESOURCES_FOLDER'], 'metadata.xml')
    
    if not os.path.exists(metadata_path):
        logger.error(f"Local metadata file not found: {metadata_path}")
        return {}
    
    try:
        with open(metadata_path, 'r', encoding='utf-8') as f:
            xml_content = f.read()
        
        entity_keys = parse_metadata_xml(xml_content)
        logger.info(f"Loaded metadata for {len(entity_keys)} entities from local file")
        return entity_keys
        
    except Exception as e:
        logger.error(f"Error loading local metadata: {str(e)}")
        return {}


def fetch_remote_metadata(destination):
    """Fetch metadata from SuccessFactors system"""
    metadata_url = f"{destination['base_url']}/odata/v2/$metadata"
    
    try:
        auth = HTTPBasicAuth(destination['username'], destination['password'])
        response = requests.get(metadata_url, auth=auth, timeout=30)
        
        if response.status_code == 200:
            entity_keys = parse_metadata_xml(response.content)
            logger.info(f"Fetched metadata for {len(entity_keys)} entities from {destination['company']}")
            return entity_keys
        else:
            logger.error(f"Failed to fetch metadata: HTTP {response.status_code}")
            return {}
            
    except Exception as e:
        logger.error(f"Error fetching remote metadata: {str(e)}")
        return {}


def get_entity_metadata(endpoint_name, metadata_source, destination=None):
    """Get entity metadata (keys and properties) for an endpoint"""
    global metadata_cache
    
    with metadata_lock:
        # Check cache first
        cache_key = f"{metadata_source}_metadata"
        if cache_key not in metadata_cache:
            # Load metadata based on source
            if metadata_source == 'local':
                metadata_cache[cache_key] = load_local_metadata()
            elif metadata_source == 'remote' and destination:
                metadata_cache[cache_key] = fetch_remote_metadata(destination)
            else:
                metadata_cache[cache_key] = {}
        
        all_metadata = metadata_cache[cache_key]
        
        # Return metadata for this specific endpoint
        return all_metadata.get(endpoint_name, {'keys': [], 'properties': []})


def get_entity_keys(endpoint_name, metadata_source, destination=None):
    """Get entity keys for an endpoint (backward compatibility)"""
    metadata = get_entity_metadata(endpoint_name, metadata_source, destination)
    return metadata.get('keys', [])


def validate_fields(excel_fields, endpoint_name, metadata_source, destination=None):
    """Validate Excel fields against entity metadata
    
    Returns:
        dict with 'valid' (bool), 'invalid_fields' (list), 'valid_fields' (list), 
        'suggestions' (dict), and 'entity_properties' (list)
    """
    # Metadata columns to exclude
    excluded_columns = ['[OPERATOR]', 'OPERATOR', '[operator]', 'operator']
    
    # Filter Excel fields
    filtered_fields = [f for f in excel_fields 
                      if f and str(f).strip() and str(f).strip() not in excluded_columns]
    
    # Get entity metadata
    metadata = get_entity_metadata(endpoint_name, metadata_source, destination)
    entity_properties = metadata.get('properties', [])
    
    if not entity_properties:
        # If no metadata available, can't validate
        return {
            'valid': True,
            'invalid_fields': [],
            'valid_fields': filtered_fields,
            'suggestions': {},
            'entity_properties': [],
            'warning': 'No metadata available for validation'
        }
    
    # Validate each field
    invalid_fields = []
    valid_fields = []
    suggestions = {}
    
    for field in filtered_fields:
        # Check for exact match (case-sensitive)
        if field in entity_properties:
            valid_fields.append(field)
        else:
            invalid_fields.append(field)
            # Find close matches for suggestions
            field_lower = field.lower()
            close_matches = [p for p in entity_properties if p.lower() == field_lower]
            if close_matches:
                suggestions[field] = close_matches[0]  # Suggest the correct case
    
    return {
        'valid': len(invalid_fields) == 0,
        'invalid_fields': invalid_fields,
        'valid_fields': valid_fields,
        'suggestions': suggestions,
        'entity_properties': entity_properties
    }


def parse_excel_worksheet(file_path, worksheet_name):
    """Parse specific worksheet from Excel file with case-insensitive matching
    
    Excel structure expected:
    - Row 1: Field names (column headers)
    - Row 2: Field labels/descriptions (skipped)
    - Row 3+: Actual data
    """
    try:
        # Get all sheet names from the Excel file
        excel_file = pd.ExcelFile(file_path)
        sheet_names = excel_file.sheet_names
        
        # Find matching sheet name (case-insensitive)
        actual_sheet_name = None
        for sheet in sheet_names:
            if sheet.lower() == worksheet_name.lower():
                actual_sheet_name = sheet
                break
        
        if not actual_sheet_name:
            logger.error(f"Worksheet '{worksheet_name}' not found (case-insensitive). Available sheets: {sheet_names}")
            return []
        
        # Read the worksheet with header in row 0 (first row)
        df = pd.read_excel(file_path, sheet_name=actual_sheet_name, header=0)
        
        # Skip row 1 (index 0 after header) which contains field labels/descriptions
        # Actual data starts from row 2 (index 1 after header)
        if len(df) > 0:
            df = df.iloc[1:]  # Skip the first data row (labels)
        
        # Remove completely empty rows
        df = df.dropna(how='all')
        
        # Reset index after dropping rows
        df = df.reset_index(drop=True)
        
        # Convert to list of dictionaries
        records = df.to_dict('records')
        logger.info(f"Parsed {len(records)} records from worksheet '{actual_sheet_name}' (matched '{worksheet_name}'), skipped label row")
        return records
    except Exception as e:
        logger.error(f"Error parsing worksheet '{worksheet_name}': {str(e)}")
        return []


def construct_odata_url(base_url, endpoint, field_names):
    """Construct OData URL with $select parameter"""
    if not field_names:
        return f"{base_url}/odata/v2/{endpoint}"
    
    # Filter out empty field names, [OPERATOR] column, and other metadata columns
    excluded_columns = ['[OPERATOR]', 'OPERATOR', '[operator]', 'operator']
    valid_fields = [f.strip() for f in field_names 
                   if f and str(f).strip() and str(f).strip() not in excluded_columns]
    
    if valid_fields:
        select_clause = ','.join(valid_fields)
        return f"{base_url}/odata/v2/{endpoint}?$select={select_clause}"
    
    return f"{base_url}/odata/v2/{endpoint}"


def upsert_data(destination, endpoint_name, odata_url, records, entity_keys=None, simulation_mode=False):
    """Upsert data to OData endpoint"""
    results = {
        'success': 0,
        'failed': 0,
        'errors': [],
        'urls': []
    }
    
    # Metadata columns to exclude from payloads
    excluded_columns = ['[OPERATOR]', 'OPERATOR', '[operator]', 'operator']
    
    if simulation_mode:
        # Simulation mode: just generate URLs and show data that will be upserted
        for idx, record in enumerate(records):
            clean_record = {k: (None if pd.isna(v) else v) for k, v in record.items() 
                           if k not in excluded_columns}
            
            # Filter out None/null values and empty strings for display
            populated_fields = {k: v for k, v in clean_record.items() 
                              if v is not None and v != '' and str(v).strip() != ''}
            
            # Generate URL with keys if available
            if entity_keys:
                key_values = []
                for key in entity_keys:
                    if key in clean_record and clean_record[key] is not None:
                        key_values.append(f"{key}='{clean_record[key]}'")
                
                if key_values:
                    key_string = ','.join(key_values)
                    url = f"{destination['base_url']}/odata/v2/{endpoint_name}({key_string})"
                else:
                    url = f"{destination['base_url']}/odata/v2/{endpoint_name}"
            else:
                url = f"{destination['base_url']}/odata/v2/{endpoint_name}"
            
            results['urls'].append({
                'record_index': idx + 1,
                'url': url,
                'method': 'POST/PUT',
                'keys': entity_keys or [],
                'populated_fields': populated_fields,
                'field_count': len(populated_fields)
            })
            results['success'] += 1
        
        return results
    
    # Real mode: perform actual upserts
    auth = HTTPBasicAuth(destination['username'], destination['password'])
    headers = {
        'Content-Type': 'application/json',
        'Accept': 'application/json'
    }
    
    for idx, record in enumerate(records):
        try:
            # Convert record to JSON, handling NaN values and excluding metadata columns
            clean_record = {k: (None if pd.isna(v) else v) for k, v in record.items()
                           if k not in excluded_columns}
            
            # Construct URL with keys for PUT (update)
            update_url = odata_url
            if entity_keys:
                key_values = []
                for key in entity_keys:
                    if key in clean_record and clean_record[key] is not None:
                        key_values.append(f"{key}='{clean_record[key]}'")
                
                if key_values:
                    key_string = ','.join(key_values)
                    update_url = f"{destination['base_url']}/odata/v2/{endpoint_name}({key_string})"
            
            # Try POST first (create)
            response = requests.post(
                odata_url,
                auth=auth,
                headers=headers,
                json=clean_record,
                timeout=30
            )
            
            if response.status_code in [200, 201]:
                results['success'] += 1
                results['urls'].append({
                    'record_index': idx + 1,
                    'url': odata_url,
                    'method': 'POST',
                    'status': 'success'
                })
            elif response.status_code == 400 and entity_keys:
                # Try PUT (update) if POST fails and we have keys
                put_response = requests.put(
                    update_url,
                    auth=auth,
                    headers=headers,
                    json=clean_record,
                    timeout=30
                )
                
                if put_response.status_code in [200, 204]:
                    results['success'] += 1
                    results['urls'].append({
                        'record_index': idx + 1,
                        'url': update_url,
                        'method': 'PUT',
                        'status': 'success'
                    })
                else:
                    results['failed'] += 1
                    error_detail = {
                        'record_index': idx + 1,
                        'status_code': put_response.status_code,
                        'error': put_response.text,
                        'url': update_url
                    }
                    results['errors'].append(error_detail)
            else:
                results['failed'] += 1
                error_detail = {
                    'record_index': idx + 1,
                    'status_code': response.status_code,
                    'error': response.text,
                    'url': odata_url,
                    'payload': clean_record
                }
                results['errors'].append(error_detail)
                
        except Exception as e:
            results['failed'] += 1
            error_detail = {
                'record_index': idx + 1,
                'error': str(e),
                'traceback': traceback.format_exc(),
                'url': odata_url
            }
            results['errors'].append(error_detail)
    
    return results


def process_upload_task(excel_path, destination, stop_endpoint, metadata_source='local', simulation_mode=False):
    """Background task to process Excel upload and upsert data"""
    global progress_data
    
    try:
        # Load endpoints configuration
        endpoints_config = load_endpoints_config()
        
        if not endpoints_config:
            with progress_lock:
                progress_data['status'] = 'error'
                progress_data['error_details'].append({
                    'message': 'No endpoints configuration found'
                })
            return
        
        # Update progress
        with progress_lock:
            progress_data['status'] = 'processing' if not simulation_mode else 'simulating'
            progress_data['total_endpoints'] = len(endpoints_config)
            progress_data['completed'] = []
            progress_data['failed'] = []
            progress_data['error_details'] = []
            progress_data['simulation_urls'] = []
        
        # Process each endpoint
        for idx, endpoint_config in enumerate(endpoints_config):
            worksheet_name = endpoint_config['description']
            endpoint_name = endpoint_config['endpoint']
            
            # Check if we should stop
            if stop_endpoint and endpoint_name == stop_endpoint:
                with progress_lock:
                    progress_data['stopped_at'] = endpoint_name
                    progress_data['status'] = 'stopped'
                logger.info(f"Stopped at endpoint: {endpoint_name}")
                break
            
            # Update current endpoint
            with progress_lock:
                progress_data['current_endpoint'] = f"{worksheet_name} ({endpoint_name})"
                progress_data['in_progress'] = [endpoint_name]
            
            logger.info(f"Processing endpoint {idx + 1}/{len(endpoints_config)}: {worksheet_name}")
            
            try:
                # Parse worksheet
                records = parse_excel_worksheet(excel_path, worksheet_name)
                
                if not records:
                    logger.warning(f"No records found in worksheet: {worksheet_name}")
                    with progress_lock:
                        progress_data['completed'].append({
                            'endpoint': endpoint_name,
                            'worksheet': worksheet_name,
                            'status': 'skipped',
                            'message': 'No records found'
                        })
                    continue
                
                # Get field names from first row (column headers)
                field_names = list(records[0].keys()) if records else []
                
                # Get only populated field names (fields that have at least one non-null value across all records)
                populated_field_names = set()
                excluded_columns = ['[OPERATOR]', 'OPERATOR', '[operator]', 'operator']
                for record in records:
                    for key, value in record.items():
                        if key not in excluded_columns and value is not None and not pd.isna(value) and str(value).strip() != '':
                            populated_field_names.add(key)
                
                logger.info(f"Found {len(populated_field_names)} populated fields out of {len(field_names)} total fields")
                
                # VALIDATE ONLY POPULATED FIELDS AGAINST METADATA
                validation = validate_fields(list(populated_field_names), endpoint_name, metadata_source, destination)
                
                if not validation['valid']:
                    # Field validation failed - report errors and stop
                    error_msg = f"Field validation failed for {endpoint_name}"
                    logger.error(error_msg)
                    logger.error(f"Invalid fields: {validation['invalid_fields']}")
                    if validation['suggestions']:
                        logger.error(f"Suggestions: {validation['suggestions']}")
                    
                    with progress_lock:
                        progress_data['failed'].append({
                            'endpoint': endpoint_name,
                            'worksheet': worksheet_name,
                            'status': 'validation_failed',
                            'validation_error': {
                                'invalid_fields': validation['invalid_fields'],
                                'suggestions': validation['suggestions'],
                                'valid_fields': validation['valid_fields'],
                                'message': f"Found {len(validation['invalid_fields'])} invalid field(s) in Excel that don't exist in {endpoint_name} entity"
                            }
                        })
                        progress_data['error_details'].append({
                            'endpoint': endpoint_name,
                            'error': error_msg,
                            'invalid_fields': validation['invalid_fields'],
                            'suggestions': validation['suggestions'],
                            'url': 'N/A'
                        })
                        progress_data['status'] = 'error'
                        progress_data['stopped_at'] = endpoint_name
                        progress_data['in_progress'] = []
                    break
                
                # Validation passed
                logger.info(f"Field validation passed: {len(validation['valid_fields'])} valid fields")
                if validation.get('warning'):
                    logger.warning(validation['warning'])
                
                # Construct OData URL
                odata_url = construct_odata_url(
                    destination['base_url'],
                    endpoint_name,
                    field_names
                )
                
                logger.info(f"OData URL: {odata_url}")
                
                # Get entity keys based on metadata source
                entity_keys = get_entity_keys(endpoint_name, metadata_source, destination)
                if entity_keys:
                    logger.info(f"Using keys for {endpoint_name}: {entity_keys}")
                
                # Upsert data (or simulate)
                results = upsert_data(destination, endpoint_name, odata_url, records, entity_keys, simulation_mode)
                
                # Update progress
                with progress_lock:
                    if simulation_mode:
                        # In simulation mode, add URLs to simulation list
                        progress_data['simulation_urls'].extend(results['urls'])
                        progress_data['completed'].append({
                            'endpoint': endpoint_name,
                            'worksheet': worksheet_name,
                            'status': 'simulated',
                            'records_processed': results['success'],
                            'urls_generated': len(results['urls'])
                        })
                    elif results['failed'] > 0:
                        progress_data['failed'].append({
                            'endpoint': endpoint_name,
                            'worksheet': worksheet_name,
                            'success': results['success'],
                            'failed': results['failed'],
                            'errors': results['errors'][:5],  # Keep first 5 errors
                            'urls': results['urls'][:5]  # Keep first 5 URLs
                        })
                        progress_data['error_details'].extend(results['errors'])
                    else:
                        progress_data['completed'].append({
                            'endpoint': endpoint_name,
                            'worksheet': worksheet_name,
                            'status': 'success',
                            'records_processed': results['success']
                        })
                    
                    progress_data['in_progress'] = []
                
                logger.info(f"Completed {worksheet_name}: {results['success']} success, {results['failed']} failed")
                
                # If there were critical errors, stop processing
                if results['failed'] > 0 and results['success'] == 0:
                    logger.error(f"Critical error at endpoint {endpoint_name}, stopping processing")
                    with progress_lock:
                        progress_data['status'] = 'error'
                        progress_data['stopped_at'] = endpoint_name
                    break
                
            except Exception as e:
                logger.error(f"Error processing endpoint {endpoint_name}: {str(e)}")
                with progress_lock:
                    progress_data['failed'].append({
                        'endpoint': endpoint_name,
                        'worksheet': worksheet_name,
                        'error': str(e),
                        'traceback': traceback.format_exc()
                    })
                    progress_data['error_details'].append({
                        'endpoint': endpoint_name,
                        'error': str(e),
                        'url': 'N/A'
                    })
                    progress_data['status'] = 'error'
                    progress_data['stopped_at'] = endpoint_name
                break
        
        # Mark as completed if not already stopped or errored
        with progress_lock:
            if progress_data['status'] == 'processing':
                progress_data['status'] = 'completed'
        
        logger.info("Processing completed")
        
    except Exception as e:
        logger.error(f"Critical error in processing task: {str(e)}")
        with progress_lock:
            progress_data['status'] = 'error'
            progress_data['error_details'].append({
                'message': 'Critical error',
                'error': str(e),
                'traceback': traceback.format_exc()
            })


@app.route('/')
def index():
    """Main page"""
    destinations = load_destinations()
    endpoints = load_endpoints_config()
    return render_template('index.html', 
                         destinations=destinations,
                         endpoints=endpoints)


@app.route('/upload', methods=['POST'])
def upload_file():
    """Handle file upload and start processing"""
    global progress_data
    
    try:
        # Check if file is present
        if 'excel_file' not in request.files:
            return jsonify({'error': 'No file uploaded'}), 400
        
        file = request.files['excel_file']
        
        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400
        
        if not allowed_file(file.filename):
            return jsonify({'error': 'Invalid file type. Only .xlsx and .xls files allowed'}), 400
        
        # Get form data
        destination_company = request.form.get('destination')
        stop_endpoint = request.form.get('stop_endpoint', '')
        metadata_source = request.form.get('metadata_source', 'local')
        simulation_mode = request.form.get('simulation_mode', 'false').lower() == 'true'
        
        if not destination_company:
            return jsonify({'error': 'No destination selected'}), 400
        
        # Find destination details
        destinations = load_destinations()
        destination = next((d for d in destinations if d['company'] == destination_company), None)
        
        if not destination:
            return jsonify({'error': 'Invalid destination selected'}), 400
        
        # Save uploaded file
        filename = secure_filename(file.filename)
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        unique_filename = f"{timestamp}_{filename}"
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], unique_filename)
        file.save(filepath)
        
        logger.info(f"File uploaded: {unique_filename}")
        
        # Reset progress
        with progress_lock:
            progress_data = {
                'status': 'starting',
                'current_endpoint': '',
                'total_endpoints': 0,
                'completed': [],
                'in_progress': [],
                'failed': [],
                'stopped_at': None,
                'error_details': [],
                'simulation_urls': []
            }
        
        # Start background processing
        thread = Thread(target=process_upload_task, args=(filepath, destination, stop_endpoint, metadata_source, simulation_mode))
        thread.daemon = True
        thread.start()
        return jsonify({
            'success': True,
            'message': 'Simulation started' if simulation_mode else 'Upload started',
            'filename': unique_filename,
            'simulation_mode': simulation_mode
        })
        
        return jsonify({
            'success': True,
            'message': 'Upload started',
            'filename': unique_filename
        })
        
    except Exception as e:
        logger.error(f"Error in upload: {str(e)}")
        return jsonify({'error': str(e)}), 500


@app.route('/progress')
def get_progress():
    """Get current progress status"""
    with progress_lock:
        return jsonify(progress_data)


@app.route('/health')
def health():
    """Health check endpoint"""
    return jsonify({'status': 'healthy'})


if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)