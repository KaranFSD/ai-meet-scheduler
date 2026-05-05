from flask import Flask, request, jsonify
from flask_cors import CORS
from pymongo import MongoClient
from pymongo.server_api import ServerApi
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
import jwt
from datetime import datetime, timedelta, timezone
from bson.objectid import ObjectId
import os
# from model import CURRENT_JWT_TOKEN #base_agent
from agent import run_agent
import tool_client 
###########################################################################################################
app = Flask(__name__)
CORS(app, resources={r"/*": {"origins": "*"}})  # Allow all origins for dev

# Use environment variable for secret key
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'your-super-secret-key-change-in-production')

###########################################################################################################

# MongoDB Connection
MONGO_URI = os.getenv('MONGO_URI', "mongodb+srv://kad:Kad1234@meet.zyd2qwp.mongodb.net/")
client = MongoClient(MONGO_URI, server_api=ServerApi('1'))

try:
    client.admin.command('ping')
    print("✅ Connected to MongoDB successfully!")
except Exception as e:
    print(f"❌ MongoDB Connection Error: {e}")

db = client['meeting_app']
users_collection = db['users']
meetings_collection = db['meetings']


###########################################################################################################

# JWT Token Decorator (Fixed)
def token_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = None
        # Get token from Authorization header
        auth_header = request.headers.get('Authorization')
        if auth_header and auth_header.startswith('Bearer '):
            token = auth_header.split(' ')[1]
        
        if not token:
            return jsonify({'message': 'Token is missing!'}), 401
        
        try:
            data = jwt.decode(token, app.config['SECRET_KEY'], algorithms=['HS256'])
            current_user = data['user_id']
        except jwt.ExpiredSignatureError:
            return jsonify({'message': 'Token has expired!'}), 401
        except jwt.InvalidTokenError:
            return jsonify({'message': 'Token is invalid!'}), 301
        
        return f(current_user, *args, **kwargs)
    return decorated

###########################################################################################################

# Verify Token (for React AuthContext)
@app.route('/api/auth/verify', methods=['GET'])
@token_required
def verify_token(current_user):
    user = users_collection.find_one({'_id': ObjectId(current_user)})
    if not user:
        return jsonify({'message': 'User not found'}), 404
    
    return jsonify({
        'user': {
            'id': str(user['_id']),
            'name': user['name'],
            'email': user['email']
        }
    }), 200

###########################################################################################################

# Register API ✅
@app.route('/api/auth/register', methods=['POST'])  # Fixed path
def register():
    data = request.get_json()

    if not data or not all(k in data for k in ['email', 'password', 'name']):
        return jsonify({'message': 'Missing required fields: name, email, password'}), 400

    if users_collection.find_one({'email': data['email']}):
        return jsonify({'message': 'User already exists'}), 409

    user = {
        'name': data['name'],
        'email': data['email'],
        'password': generate_password_hash(data['password']),
        'created_at': datetime.now(timezone.utc)
    }

    result = users_collection.insert_one(user)
    return jsonify({
        'message': 'User registered successfully', 
        'user_id': str(result.inserted_id)
    }), 201

###########################################################################################################

# Login API ✅
@app.route('/api/auth/login', methods=['POST'])  # Fixed path
def login():
    data = request.get_json()

    if not data or not all(k in data for k in ['email', 'password']):
        return jsonify({'message': 'Missing email or password'}), 400

    user = users_collection.find_one({'email': data['email']})

    if not user or not check_password_hash(user['password'], data['password']):
        return jsonify({'message': 'Invalid email or password'}), 401

    token = jwt.encode({
        'user_id': str(user['_id']),
        'exp': datetime.now(timezone.utc) + timedelta(hours=24)
    }, app.config['SECRET_KEY'], algorithm='HS256')

    return jsonify({
        'message': 'Login successful', 
        'token': token, 
        'user': {
            'id': str(user['_id']), 
            'name': user['name'], 
            'email': user['email']
        }
    }), 200

###########################################################################################################

# Get User Meetings ✅ Fixed path & route
@app.route('/api/meetings', methods=['GET'])  # Fixed: /api/meetings (GET)
@token_required
def get_meetings(current_user):
    meetings = list(meetings_collection.find({'user_id': current_user}).sort('start_time', -1))
    
    for meeting in meetings:
        meeting['_id'] = str(meeting['_id'])
        # Convert datetime to ISO string for frontend
        if 'start_time' in meeting:
            meeting['start'] = meeting['start_time'].isoformat()
            meeting['end'] = (meeting['start_time'] + timedelta(minutes=meeting.get('duration', 60))).isoformat()
    
    return jsonify({'meetings': meetings}), 200

###########################################################################################################

# Create Meeting ✅
@app.route('/api/meetings', methods=['POST'])
@token_required
def create_meeting(current_user):
    data = request.get_json()

    if not data or not all(k in data for k in ['title', 'start_time', 'duration']):
        return jsonify({'message': 'Missing required fields: title, start_time, duration'}), 400

    meeting = {
        'user_id': current_user,
        'title': data['title'],
        'description': data.get('description', ''),
        'start_time': datetime.fromisoformat(data['start_time']),
        'duration': int(data['duration']),
        'participants': data.get('participants', []),
        'created_at': datetime.now(timezone.utc)
    }

    result = meetings_collection.insert_one(meeting)
    return jsonify({'message': 'Meeting created successfully', 'meeting_id': str(result.inserted_id)}), 201

###########################################################################################################

# Update Meeting ✅
@app.route('/api/meetings/<meeting_id>', methods=['PUT'])
@token_required
def update_meeting(current_user, meeting_id):
    data = request.get_json()
    
    update_data = {}
    if 'title' in data:
        update_data['title'] = data['title']
    if 'description' in data:
        update_data['description'] = data['description']
    if 'start_time' in data:
        update_data['start_time'] = datetime.fromisoformat(data['start_time'])
    if 'duration' in data:
        update_data['duration'] = int(data['duration'])
    if 'participants' in data:
        update_data['participants'] = data['participants']

    result = meetings_collection.update_one(
        {'_id': ObjectId(meeting_id), 'user_id': current_user},
        {'$set': update_data}
    )

    if result.matched_count == 0:
        return jsonify({'message': 'Meeting not found or unauthorized'}), 404

    return jsonify({'message': 'Meeting updated successfully'}), 200

###########################################################################################################

# Get Meeting by ID ✅
@app.route('/api/meetings/<meeting_id>', methods=['GET'])
@token_required
def get_meeting(current_user, meeting_id):
    try:
        meeting = meetings_collection.find_one({'_id': ObjectId(meeting_id), 'user_id': current_user})
        if not meeting:
            return jsonify({'message': 'Meeting not found or unauthorized'}), 404
        
        meeting['_id'] = str(meeting['_id'])
        meeting['start'] = meeting['start_time'].isoformat()
        meeting['end'] = (meeting['start_time'] + timedelta(minutes=meeting.get('duration', 60))).isoformat()
        
        return jsonify({'meeting': meeting}), 200
    except Exception as e:
        return jsonify({'message': f'Error retrieving meeting: {str(e)}'}), 500

###########################################################################################################

# Get Meetings by Date Range ✅
@app.route('/api/meetings/range', methods=['GET'])
@token_required
def get_meetings_by_date_range(current_user):
    try:
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')
        
        if not start_date or not end_date:
            return jsonify({'message': 'Missing start_date or end_date parameters'}), 400
        
        start_datetime = datetime.fromisoformat(start_date)
        end_datetime = datetime.fromisoformat(end_date)
        
        meetings = list(meetings_collection.find({
            'user_id': current_user,
            'start_time': {
                '$gte': start_datetime,
                '$lte': end_datetime
            }
        }).sort('start_time', 1))
        
        for meeting in meetings:
            meeting['_id'] = str(meeting['_id'])
            meeting['start'] = meeting['start_time'].isoformat()
            meeting['end'] = (meeting['start_time'] + timedelta(minutes=meeting.get('duration', 60))).isoformat()
        
        return jsonify({'meetings': meetings}), 200
    except Exception as e:
        return jsonify({'message': f'Error retrieving meetings: {str(e)}'}), 500

###########################################################################################################

# Get Upcoming Meetings ✅
@app.route('/api/meetings/upcoming', methods=['GET'])
@token_required
def get_upcoming_meetings(current_user):
    try:
        limit = int(request.args.get('limit', 10))
        now = datetime.now(timezone.utc)
        
        meetings = list(meetings_collection.find({
            'user_id': current_user,
            'start_time': {'$gte': now}
        }).sort('start_time', 1).limit(limit))
        
        for meeting in meetings:
            meeting['_id'] = str(meeting['_id'])
            meeting['start'] = meeting['start_time'].isoformat()
            meeting['end'] = (meeting['start_time'] + timedelta(minutes=meeting.get('duration', 60))).isoformat()
        
        return jsonify({'meetings': meetings}), 200
    except Exception as e:
        return jsonify({'message': f'Error retrieving upcoming meetings: {str(e)}'}), 500

###########################################################################################################

# Check Meeting Conflicts ✅
@app.route('/api/meetings/conflicts', methods=['POST'])
@token_required
def check_meeting_conflicts(current_user):
    try:
        data = request.get_json()
        if not data or not all(k in data for k in ['start_time', 'duration']):
            return jsonify({'message': 'Missing required fields: start_time, duration'}), 400
        
        proposed_start = datetime.fromisoformat(data['start_time'])
        proposed_end = proposed_start + timedelta(minutes=int(data['duration']))
        
        # Find overlapping meetings
        conflicts = list(meetings_collection.find({
            'user_id': current_user,
            '$or': [
                {
                    'start_time': {'$lt': proposed_end},
                    '$expr': {
                        '$gt': [
                            {'$add': ['$start_time', {'$multiply': ['$duration', 60000]}]},  # Convert minutes to milliseconds
                            proposed_start
                        ]
                    }
                }
            ]
        }))
        
        conflict_details = []
        for conflict in conflicts:
            conflict['_id'] = str(conflict['_id'])
            conflict['start'] = conflict['start_time'].isoformat()
            conflict['end'] = (conflict['start_time'] + timedelta(minutes=conflict.get('duration', 60))).isoformat()
            conflict_details.append(conflict)
        
        return jsonify({
            'has_conflicts': len(conflicts) > 0,
            'conflicts': conflict_details
        }), 200
    except Exception as e:
        return jsonify({'message': f'Error checking conflicts: {str(e)}'}), 500

###########################################################################################################

# Update Meeting Participants ✅
@app.route('/api/meetings/<meeting_id>/participants', methods=['PUT'])
@token_required
def update_meeting_participants(current_user, meeting_id):
    try:
        data = request.get_json()
        if not data or 'participants' not in data:
            return jsonify({'message': 'Missing participants field'}), 400
        
        result = meetings_collection.update_one(
            {'_id': ObjectId(meeting_id), 'user_id': current_user},
            {'$set': {'participants': data['participants']}}
        )
        
        if result.matched_count == 0:
            return jsonify({'message': 'Meeting not found or unauthorized'}), 404
        
        return jsonify({'message': 'Participants updated successfully'}), 200
    except Exception as e:
        return jsonify({'message': f'Error updating participants: {str(e)}'}), 500

###########################################################################################################

# Add Meeting Notes ✅
@app.route('/api/meetings/<meeting_id>/notes', methods=['POST'])
@token_required
def add_meeting_notes(current_user, meeting_id):
    try:
        data = request.get_json()
        if not data or 'notes' not in data:
            return jsonify({'message': 'Missing notes field'}), 400
        
        note = {
            'content': data['notes'],
            'created_at': datetime.now(timezone.utc),
            'created_by': current_user
        }
        
        result = meetings_collection.update_one(
            {'_id': ObjectId(meeting_id), 'user_id': current_user},
            {'$push': {'notes': note}}
        )
        
        if result.matched_count == 0:
            return jsonify({'message': 'Meeting not found or unauthorized'}), 404
        
        return jsonify({'message': 'Notes added successfully'}), 200
    except Exception as e:
        return jsonify({'message': f'Error adding notes: {str(e)}'}), 500

###########################################################################################################

# Get User Profile ✅
@app.route('/api/user/profile', methods=['GET'])
@token_required
def get_user_profile(current_user):
    try:
        user = users_collection.find_one({'_id': ObjectId(current_user)})
        if not user:
            return jsonify({'message': 'User not found'}), 404
        
        # Remove sensitive data
        user_data = {
            'id': str(user['_id']),
            'name': user['name'],
            'email': user['email'],
            'preferences': user.get('preferences', {}),
            'created_at': user['created_at'].isoformat()
        }
        
        return jsonify({'user': user_data}), 200
    except Exception as e:
        return jsonify({'message': f'Error retrieving profile: {str(e)}'}), 500

###########################################################################################################

# Update User Preferences ✅
@app.route('/api/user/preferences', methods=['PUT'])
@token_required
def update_user_preferences(current_user):
    try:
        data = request.get_json()
        if not data:
            return jsonify({'message': 'No preferences provided'}), 400
        
        # Update preferences (merge with existing)
        result = users_collection.update_one(
            {'_id': ObjectId(current_user)},
            {'$set': {'preferences': data}}
        )
        
        if result.matched_count == 0:
            return jsonify({'message': 'User not found'}), 404
        
        return jsonify({'message': 'Preferences updated successfully'}), 200
    except Exception as e:
        return jsonify({'message': f'Error updating preferences: {str(e)}'}), 500

###########################################################################################################

# AI Chat API ✅ Fixed path
@app.route('/api/ai/chat', methods=['POST'])  # Fixed path to match React
@token_required
def chat(current_user):
    print("Received chat request from user:", current_user)
    data = request.get_json()
    print("Request data:", data)
    if not data or not data.get('message'):
        print("No message found in request")
        return jsonify({'message': 'Missing message'}), 400

    # Extract JWT token
    print("Extracting JWT token from headers")
    token = request.headers.get("Authorization")
    if not token or not token.startswith("Bearer "):
        return jsonify({'message': 'Invalid token'}), 401
    
    jwt_token = token.split(" ")[1]
    print("Extracted JWT token:", jwt_token)
    try:
        # Set the JWT token in tool_client so it can be used for MCP server calls
        tool_client.CURRENT_JWT_TOKEN[0] = jwt_token
        
        user_message = data['message']

        response = run_agent(user_message)
        content = response #.get('output', 'Sorry, I encountered an error processing your request.')
        
        # Check if action was performed (for React to refresh meetings)
        action_performed = True
        # action_performed = 'successfully' in str(response).lower()
        
        return jsonify({
            'response': content,
            'actionPerformed': action_performed,
            'user_id': current_user,
        }), 200
        
    except Exception as e:
        return jsonify({
            'response': f'Sorry, I encountered an error: {str(e)}',
            'actionPerformed': False
        }), 500

###########################################################################################################

if __name__ == '__main__':
    print("🚀 Starting Flask API on http://localhost:5000")
    print("📱 React app should connect to http://localhost:5000")
    app.run(debug=True, host='0.0.0.0', port=5000)