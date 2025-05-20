import os
import time
from flask import request, jsonify
from werkzeug.utils import secure_filename
from config import load_school_settings, save_school_settings

def register_school_api(app):
    """Register the school info API endpoint"""
    
    @app.route('/api/school/update', methods=['POST'])
    def api_update_school_info():
        """API endpoint to update school information in config"""
        try:
            # Get form data
            school_name = request.form.get('schoolName', '')
            school_address = request.form.get('schoolAddress', '')
            school_contact = request.form.get('schoolContact', '')
            school_established = request.form.get('schoolEstablished', '')
            
            # Handle logo upload if present
            logo_filename = None
            if 'schoolLogo' in request.files:
                logo_file = request.files['schoolLogo']
                
                # Only process if a file was actually selected
                if logo_file and logo_file.filename:
                    # Check if the file has an allowed extension
                    allowed_extensions = {'png', 'jpg', 'jpeg', 'gif'}
                    if '.' in logo_file.filename:
                        file_ext = logo_file.filename.rsplit('.', 1)[1].lower()
                        if file_ext in allowed_extensions:
                            # Generate a secure filename
                            filename = secure_filename(logo_file.filename)
                            # Add timestamp to prevent filename conflicts
                            logo_filename = f"school_logo_{int(time.time())}.{file_ext}"
                            
                            # Save the file
                            upload_folder = app.config.get('UPLOAD_FOLDER', 'static/uploads')
                            os.makedirs(upload_folder, exist_ok=True)
                            logo_file.save(os.path.join(upload_folder, logo_filename))
                        else:
                            return jsonify({'success': False, 'error': 'अवैध फाइल प्रकार. फक्त PNG, JPG, JPEG, GIF फाइल्स स्वीकारल्या जातात.'}), 400
            
            # Load current settings
            current_settings = load_school_settings()
            
            # Update settings
            updated_settings = {
                'name': school_name,
                'address': school_address,
                'contact': school_contact,
                'established': school_established,
                'logo': logo_filename if logo_filename else current_settings.get('logo')
            }
            
            # Save updated settings
            save_school_settings(updated_settings)
            
            # Update app config with new values
            app.config['SCHOOL_NAME'] = updated_settings['name']
            app.config['SCHOOL_ADDRESS'] = updated_settings['address']
            app.config['SCHOOL_CONTACT'] = updated_settings['contact']
            app.config['SCHOOL_ESTABLISHED'] = updated_settings['established']
            app.config['SCHOOL_LOGO'] = updated_settings['logo']
            
            return jsonify({
                'success': True,
                'message': 'शाळेची माहिती यशस्वीरित्या अपडेट केली आहे.'
            })
            
        except Exception as e:
            print(f"Error updating school info: {str(e)}")
            return jsonify({
                'success': False,
                'error': f'शाळेची माहिती अपडेट करताना त्रुटी आली: {str(e)}'
            }), 500
    
    return app