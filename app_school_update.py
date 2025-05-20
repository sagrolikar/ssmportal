import os
import time
from flask import Flask, request, jsonify
from werkzeug.utils import secure_filename
from config import load_school_settings, save_school_settings

def add_school_update_endpoint(app):
    """Adds the school update endpoint to the Flask app"""
    
    @app.route('/api/school/update', methods=['POST'])
    def api_update_school_info():
        """Update school information in config"""
        try:
            # Get form data
            school_name = request.form.get('schoolName', '')
            school_address = request.form.get('schoolAddress', '')
            school_contact = request.form.get('schoolContact', '')
            school_established = request.form.get('schoolEstablished', '')
            
            # Handle logo upload if present
            logo_filename = None
            if 'schoolLogo' in request.files and request.files['schoolLogo'].filename:
                logo_file = request.files['schoolLogo']
                filename = logo_file.filename
                
                # Check if the file has an allowed extension
                allowed_extensions = app.config.get('ALLOWED_EXTENSIONS', {'png', 'jpg', 'jpeg', 'gif'})
                if filename and '.' in filename and filename.rsplit('.', 1)[1].lower() in allowed_extensions:
                    # Generate a secure filename
                    secure_name = secure_filename(filename)
                    # Add timestamp to prevent filename conflicts
                    file_ext = os.path.splitext(secure_name)[1]
                    logo_filename = f"school_logo_{int(time.time())}{file_ext}"
                    
                    # Save the file
                    logo_file.save(os.path.join(app.config['UPLOAD_FOLDER'], logo_filename))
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