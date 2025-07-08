"""
Setup script for creating initial organizations in the database
"""
from app import app, db
from models import Organization

def create_organizations():
    """Create the 5 organizations under Sanskruti Samvardhan Mandal"""
    
    organizations = [
        {
            'code': 'SCSHS',
            'name': 'श्री छत्रपती शिवाजी हायस्कूल',
            'full_name': 'संस्कृती संवर्धन मंडळ श्री छत्रपती शिवाजी हायस्कूल',
            'address': '',
            'contact': '',
            'email': '',
            'established': ''
        },
        {
            'code': 'SCSSV',
            'name': 'श्री शाहू सैनिकी विद्यालय',
            'full_name': 'संस्कृती संवर्धन मंडळ श्री शाहू सैनिकी विद्यालय',
            'address': '',
            'contact': '',
            'email': '',
            'established': ''
        },
        {
            'code': 'JBS',
            'name': 'श्री छत्रपती जूनियर बेसिक स्कूल',
            'full_name': 'संस्कृती संवर्धन मंडळ श्री छत्रपती जूनियर बेसिक स्कूल',
            'address': '',
            'contact': '',
            'email': '',
            'established': ''
        },
        {
            'code': 'MES',
            'name': 'मिलेनियम स्कूल',
            'full_name': 'संस्कृती संवर्धन मंडळ मिलेनियम स्कूल',
            'address': '',
            'contact': '',
            'email': '',
            'established': ''
        },
        {
            'code': 'KVK',
            'name': 'कृषी विद्यान केंद्र',
            'full_name': 'संस्कृती संवर्धन मंडळ कृषी विद्यान केंद्र',
            'address': '',
            'contact': '',
            'email': '',
            'established': ''
        }
    ]
    
    with app.app_context():
        # Create tables first
        db.create_all()
        
        # Check if organizations already exist
        existing_count = Organization.query.count()
        if existing_count > 0:
            print(f"Organizations already exist: {existing_count} found")
            return
        
        # Create organizations
        for org_data in organizations:
            org = Organization(**org_data)
            db.session.add(org)
        
        try:
            db.session.commit()
            print("Successfully created all 5 organizations!")
            
            # Display created organizations
            orgs = Organization.query.all()
            for org in orgs:
                print(f"- {org.code}: {org.name}")
                
        except Exception as e:
            db.session.rollback()
            print(f"Error creating organizations: {e}")

if __name__ == "__main__":
    create_organizations()