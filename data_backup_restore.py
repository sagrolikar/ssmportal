#!/usr/bin/env python3
"""
डेटा बैकअप और रिस्टोर सिस्टम
================================
यह script development database से data export करके production में import करने के लिए है।

Usage:
1. Deployment से पहले: python data_backup_restore.py export
2. Deployment के बाद: python data_backup_restore.py import
"""

import json
import os
import sys
from datetime import datetime
from organization_app import app, db, StudentData, Alumni, CoordinationTopic, SocialMediaPost

def export_data():
    """Export all data from database to JSON file"""
    with app.app_context():
        try:
            data = {
                'export_date': datetime.now().isoformat(),
                'student_uploads': [],
                'alumni': [],
                'coordination_topics': [],
                'social_media_posts': []
            }
            
            # Export StudentData (stored as JSON in database)
            student_uploads = StudentData.query.all()
            for upload in student_uploads:
                data['student_uploads'].append({
                    'teacher_username': upload.teacher_username,
                    'teacher_id': upload.teacher_id,
                    'class_name': upload.class_name,
                    'standard': upload.standard,
                    'division': upload.division,
                    'department': upload.department,
                    'file_name': upload.file_name,
                    'student_json_data': upload.student_json_data,
                    'total_students': upload.total_students,
                    'is_active': upload.is_active
                })
            
            # Export Alumni
            alumni_list = Alumni.query.all()
            for alum in alumni_list:
                data['alumni'].append({
                    'name': alum.name,
                    'batch_year': alum.batch_year,
                    'profession': alum.profession,
                    'mobile': alum.mobile,
                    'department': alum.department,
                    'class_type': alum.class_type,
                    'district': alum.district,
                    'address': alum.address,
                    'current_job': alum.current_job,
                    'office': alum.office,
                    'position': alum.position,
                    'current_dept': alum.current_dept
                })
            
            # Export Coordination Topics
            topics = CoordinationTopic.query.all()
            for topic in topics:
                data['coordination_topics'].append({
                    'subject': topic.subject,
                    'description': topic.description,
                    'priority': topic.priority,
                    'submitter': topic.submitter,
                    'department': topic.department,
                    'department_code': topic.department_code,
                    'status': topic.status
                })
            
            # Export Social Media Posts
            posts = SocialMediaPost.query.all()
            for post in posts:
                data['social_media_posts'].append({
                    'content': post.content,
                    'posted_by': post.posted_by,
                    'department': post.department,
                    'department_code': post.department_code,
                    'hashtags': post.hashtags,
                    'status': post.status
                })
            
            # Save to file
            backup_file = f"data_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            with open(backup_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            
            print(f"✅ डेटा बैकअप सफल! फ़ाइल: {backup_file}")
            print(f"📊 Export किया गया:")
            print(f"   - {len(data['student_uploads'])} class uploads")
            print(f"   - {len(data['alumni'])} alumni")
            print(f"   - {len(data['coordination_topics'])} coordination topics")
            print(f"   - {len(data['social_media_posts'])} social media posts")
            
            return backup_file
            
        except Exception as e:
            print(f"❌ Export error: {str(e)}")
            sys.exit(1)

def import_data(filename=None):
    """Import data from JSON file to database"""
    with app.app_context():
        try:
            # Find latest backup file if not specified
            if not filename:
                import glob
                backup_files = glob.glob("data_backup_*.json")
                if not backup_files:
                    print("❌ कोई backup file नहीं मिली!")
                    return
                filename = sorted(backup_files)[-1]  # Get latest file
            
            print(f"📂 Import कर रहे हैं: {filename}")
            
            with open(filename, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # Import StudentData uploads
            upload_count = 0
            for upload_data in data.get('student_uploads', []):
                # Check if upload already exists
                existing = StudentData.query.filter_by(
                    teacher_username=upload_data['teacher_username'],
                    class_name=upload_data['class_name'],
                    department=upload_data.get('department', 'SCSHS')
                ).first()
                
                if existing:
                    # Update existing record
                    existing.student_json_data = upload_data['student_json_data']
                    existing.total_students = upload_data['total_students']
                    existing.last_updated = datetime.utcnow()
                else:
                    # Create new record
                    upload = StudentData(
                        teacher_username=upload_data['teacher_username'],
                        teacher_id=upload_data['teacher_id'],
                        class_name=upload_data['class_name'],
                        standard=upload_data['standard'],
                        division=upload_data['division'],
                        department=upload_data.get('department', 'SCSHS'),
                        file_name=upload_data['file_name'],
                        student_json_data=upload_data['student_json_data'],
                        total_students=upload_data['total_students'],
                        is_active=upload_data.get('is_active', True)
                    )
                    db.session.add(upload)
                    upload_count += 1
            
            # Import Alumni
            alumni_count = 0
            for alum_data in data['alumni']:
                existing = Alumni.query.filter_by(
                    name=alum_data['name'],
                    batch_year=alum_data['batch_year'],
                    mobile=alum_data['mobile']
                ).first()
                
                if not existing:
                    alumni = Alumni(
                        name=alum_data['name'],
                        batch_year=alum_data['batch_year'],
                        profession=alum_data['profession'],
                        mobile=alum_data['mobile'],
                        department=alum_data.get('department', 'Unknown'),
                        class_type=alum_data.get('class_type', 'Unknown'),
                        district=alum_data.get('district', 'Unknown'),
                        address=alum_data.get('address', 'Unknown'),
                        current_job=alum_data.get('current_job', 'Unknown'),
                        office=alum_data.get('office', 'Unknown'),
                        position=alum_data.get('position', 'Unknown'),
                        current_dept=alum_data.get('current_dept', 'Unknown')
                    )
                    db.session.add(alumni)
                    alumni_count += 1
            
            # Import Coordination Topics
            topic_count = 0
            for topic_data in data.get('coordination_topics', []):
                existing = CoordinationTopic.query.filter_by(
                    subject=topic_data['subject'],
                    department_code=topic_data['department_code']
                ).first()
                
                if not existing:
                    topic = CoordinationTopic(
                        subject=topic_data['subject'],
                        description=topic_data.get('description'),
                        priority=topic_data['priority'],
                        submitter=topic_data['submitter'],
                        department=topic_data['department'],
                        department_code=topic_data['department_code'],
                        status=topic_data.get('status', 'pending')
                    )
                    db.session.add(topic)
                    topic_count += 1
            
            # Import Social Media Posts
            post_count = 0
            for post_data in data.get('social_media_posts', []):
                existing = SocialMediaPost.query.filter_by(
                    content=post_data['content'],
                    department_code=post_data['department_code']
                ).first()
                
                if not existing:
                    post = SocialMediaPost(
                        content=post_data['content'],
                        posted_by=post_data['posted_by'],
                        department=post_data['department'],
                        department_code=post_data['department_code'],
                        hashtags=post_data.get('hashtags'),
                        status=post_data.get('status', 'pending')
                    )
                    db.session.add(post)
                    post_count += 1
            
            # Commit all changes
            db.session.commit()
            
            print(f"✅ डेटा import सफल!")
            print(f"📊 Import किया गया:")
            print(f"   - {upload_count} नए class uploads")
            print(f"   - {alumni_count} नए alumni")
            print(f"   - {topic_count} नए coordination topics")
            print(f"   - {post_count} नए social media posts")
            
        except Exception as e:
            print(f"❌ Import error: {str(e)}")
            db.session.rollback()
            sys.exit(1)

def main():
    if len(sys.argv) < 2:
        print("Usage: python data_backup_restore.py [export|import] [filename]")
        sys.exit(1)
    
    command = sys.argv[1].lower()
    
    if command == 'export':
        export_data()
    elif command == 'import':
        filename = sys.argv[2] if len(sys.argv) > 2 else None
        import_data(filename)
    else:
        print(f"Unknown command: {command}")
        print("Use 'export' or 'import'")
        sys.exit(1)

if __name__ == '__main__':
    main()