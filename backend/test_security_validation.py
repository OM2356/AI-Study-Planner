import json
import pytest
from app import create_app
from models import db, User

def test_registration_validation():
    app = create_app()
    app.config['TESTING'] = True
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'

    with app.app_context():
        db.create_all()

    client = app.test_client()

    # Test 1: Missing fields
    resp = client.post('/api/register', json={})
    assert resp.status_code == 400
    assert "Missing fields" in resp.get_json()['error']

    # Test 2: Invalid username (too short)
    resp = client.post('/api/register', json={'username': 'ab', 'email': 'test@example.com', 'password': 'password123'})
    assert resp.status_code == 400
    assert "Username must be between 3 and 30 characters" in resp.get_json()['error']

    # Test 3: Invalid email format
    resp = client.post('/api/register', json={'username': 'testuser', 'email': 'bademail', 'password': 'password123'})
    assert resp.status_code == 400
    assert "Invalid email address format" in resp.get_json()['error']

    # Test 4: Invalid password (too short)
    resp = client.post('/api/register', json={'username': 'testuser', 'email': 'test@example.com', 'password': '123'})
    assert resp.status_code == 400
    assert "Password must be between 8 and 128 characters long" in resp.get_json()['error']

    # Test 4b: Invalid password (too long)
    resp = client.post('/api/register', json={'username': 'testuser', 'email': 'test@example.com', 'password': 'a' * 129})
    assert resp.status_code == 400
    assert "Password must be between 8 and 128 characters long" in resp.get_json()['error']

    # Test 5: Valid registration
    resp = client.post('/api/register', json={'username': 'testuser', 'email': 'test@example.com', 'password': 'password123'})
    assert resp.status_code == 201

    # Test 6: Duplicate username
    resp = client.post('/api/register', json={'username': 'testuser', 'email': 'other@example.com', 'password': 'password123'})
    assert resp.status_code == 400
    assert "Username already exists" in resp.get_json()['error']


def test_login_validation():
    app = create_app()
    app.config['TESTING'] = True
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'

    with app.app_context():
        db.create_all()

    client = app.test_client()

    # Create user for login testing
    resp = client.post('/api/register', json={'username': 'testlogin', 'email': 'login@example.com', 'password': 'password123'})
    assert resp.status_code == 201

    # Login with normal credentials
    resp = client.post('/api/login', json={'username': 'testlogin', 'password': 'password123'})
    assert resp.status_code == 200

    # Login with missing username
    resp = client.post('/api/login', json={'password': 'password123'})
    assert resp.status_code == 400
    assert "Missing fields" in resp.get_json()['error']

    # Login with too long password (> 128 characters)
    resp = client.post('/api/login', json={'username': 'testlogin', 'password': 'a' * 129})
    assert resp.status_code == 401
    assert "Invalid credentials" in resp.get_json()['error']


def test_plan_generation_validation():
    app = create_app()
    app.config['TESTING'] = True
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'

    with app.app_context():
        db.create_all()

    client = app.test_client()

    # Register user to get JWT token
    resp = client.post('/api/register', json={'username': 'planuser', 'email': 'plan@example.com', 'password': 'password123'})
    assert resp.status_code == 201
    token = resp.get_json()['token']
    headers = {'Authorization': f'Bearer {token}'}

    # Test 1: Invalid subject (too long)
    resp = client.post('/api/generate-plan', json={'subject': 'A' * 101, 'days': 7, 'hours': 2, 'level': 'Beginner'}, headers=headers)
    assert resp.status_code == 400
    assert "Subject must be a non-empty string under 100 characters" in resp.get_json()['error']

    # Test 2: Invalid level (too long)
    resp = client.post('/api/generate-plan', json={'subject': 'DSA', 'days': 7, 'hours': 2, 'level': 'A' * 51}, headers=headers)
    assert resp.status_code == 400
    assert "Level must be a non-empty string under 50 characters" in resp.get_json()['error']

    # Test 3: Invalid days (too low)
    resp = client.post('/api/generate-plan', json={'subject': 'DSA', 'days': 0, 'hours': 2, 'level': 'Beginner'}, headers=headers)
    assert resp.status_code == 400
    assert "Days must be between 1 and 365" in resp.get_json()['error']

    # Test 4: Invalid days (too high)
    resp = client.post('/api/generate-plan', json={'subject': 'DSA', 'days': 366, 'hours': 2, 'level': 'Beginner'}, headers=headers)
    assert resp.status_code == 400
    assert "Days must be between 1 and 365" in resp.get_json()['error']

    # Test 5: Invalid days (not an integer)
    resp = client.post('/api/generate-plan', json={'subject': 'DSA', 'days': 'abc', 'hours': 2, 'level': 'Beginner'}, headers=headers)
    assert resp.status_code == 400
    assert "Days must be an integer" in resp.get_json()['error']

    # Test 6: Invalid hours (too low)
    resp = client.post('/api/generate-plan', json={'subject': 'DSA', 'days': 7, 'hours': 0, 'level': 'Beginner'}, headers=headers)
    assert resp.status_code == 400
    assert "Hours per day must be between 0.1 and 24.0" in resp.get_json()['error']

    # Test 7: Invalid hours (too high)
    resp = client.post('/api/generate-plan', json={'subject': 'DSA', 'days': 7, 'hours': 24.1, 'level': 'Beginner'}, headers=headers)
    assert resp.status_code == 400
    assert "Hours per day must be between 0.1 and 24.0" in resp.get_json()['error']

    # Test 8: Invalid hours (not a number)
    resp = client.post('/api/generate-plan', json={'subject': 'DSA', 'days': 7, 'hours': 'abc', 'level': 'Beginner'}, headers=headers)
    assert resp.status_code == 400
    assert "Hours must be a number" in resp.get_json()['error']

    # Test 9: Valid generation
    resp = client.post('/api/generate-plan', json={'subject': 'DSA', 'days': 7, 'hours': 2, 'level': 'Beginner'}, headers=headers)
    assert resp.status_code == 201


def test_security_headers():
    app = create_app()
    app.config['TESTING'] = True
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'

    with app.app_context():
        db.create_all()

    client = app.test_client()
    resp = client.get('/api/health')
    assert resp.status_code == 200
    assert resp.headers.get('X-Frame-Options') == 'DENY'
    assert resp.headers.get('X-Content-Type-Options') == 'nosniff'
    assert resp.headers.get('X-XSS-Protection') == '1; mode=block'
    assert resp.headers.get('Referrer-Policy') == 'no-referrer'


def test_flashcard_validations():
    app = create_app()
    app.config['TESTING'] = True
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'

    with app.app_context():
        db.create_all()

    client = app.test_client()

    # Register/Login to get JWT token
    resp = client.post('/api/register', json={'username': 'testfc', 'email': 'testfc@example.com', 'password': 'password123'})
    assert resp.status_code == 201
    token = resp.get_json()['token']
    headers = {'Authorization': f'Bearer {token}'}

    # Generate a plan first
    resp = client.post('/api/generate-plan', json={'subject': 'DSA', 'days': 3, 'hours': 2, 'level': 'Beginner'}, headers=headers)
    assert resp.status_code == 201
    plan_id = resp.get_json()['id']

    # --- POST /api/flashcards ---
    # Missing fields
    resp = client.post('/api/flashcards', json={}, headers=headers)
    assert resp.status_code == 400
    assert "Missing required fields" in resp.get_json()['error']

    # plan_id not integer
    resp = client.post('/api/flashcards', json={'plan_id': 'abc', 'question': 'Q', 'answer': 'A', 'topic': 'T'}, headers=headers)
    assert resp.status_code == 400
    assert "plan_id must be an integer" in resp.get_json()['error']

    # question invalid type or empty
    resp = client.post('/api/flashcards', json={'plan_id': plan_id, 'question': 123, 'answer': 'A', 'topic': 'T'}, headers=headers)
    assert resp.status_code == 400
    assert "Question must be a non-empty string" in resp.get_json()['error']

    resp = client.post('/api/flashcards', json={'plan_id': plan_id, 'question': ' ', 'answer': 'A', 'topic': 'T'}, headers=headers)
    assert resp.status_code == 400
    assert "Question must be a non-empty string" in resp.get_json()['error']

    # question too long (> 2000)
    resp = client.post('/api/flashcards', json={'plan_id': plan_id, 'question': 'Q' * 2001, 'answer': 'A', 'topic': 'T'}, headers=headers)
    assert resp.status_code == 400
    assert "Question must be a non-empty string" in resp.get_json()['error']

    # answer invalid type or empty
    resp = client.post('/api/flashcards', json={'plan_id': plan_id, 'question': 'Q', 'answer': '', 'topic': 'T'}, headers=headers)
    assert resp.status_code == 400
    assert "Answer must be a non-empty string" in resp.get_json()['error']

    # answer too long (> 2000)
    resp = client.post('/api/flashcards', json={'plan_id': plan_id, 'question': 'Q', 'answer': 'A' * 2001, 'topic': 'T'}, headers=headers)
    assert resp.status_code == 400
    assert "Answer must be a non-empty string" in resp.get_json()['error']

    # topic invalid type or empty
    resp = client.post('/api/flashcards', json={'plan_id': plan_id, 'question': 'Q', 'answer': 'A', 'topic': None}, headers=headers)
    assert resp.status_code == 400
    assert "Missing required fields" in resp.get_json()['error']

    # topic too long (> 255)
    resp = client.post('/api/flashcards', json={'plan_id': plan_id, 'question': 'Q', 'answer': 'A', 'topic': 'T' * 256}, headers=headers)
    assert resp.status_code == 400
    assert "Topic must be a non-empty string" in resp.get_json()['error']

    # Valid flashcard creation
    resp = client.post('/api/flashcards', json={'plan_id': plan_id, 'question': 'Valid Q', 'answer': 'Valid A', 'topic': 'Valid T'}, headers=headers)
    assert resp.status_code == 201
    fc_id = resp.get_json()['id']

    # --- PUT /api/flashcards/<id> ---
    # Invalid question type or too long
    resp = client.put(f'/api/flashcards/{fc_id}', json={'question': 'Q' * 2001}, headers=headers)
    assert resp.status_code == 400
    assert "Question must be a non-empty string" in resp.get_json()['error']

    # Invalid answer empty
    resp = client.put(f'/api/flashcards/{fc_id}', json={'answer': ' '}, headers=headers)
    assert resp.status_code == 400
    assert "Answer must be a non-empty string" in resp.get_json()['error']

    # Invalid topic too long (> 255)
    resp = client.put(f'/api/flashcards/{fc_id}', json={'topic': 'T' * 256}, headers=headers)
    assert resp.status_code == 400
    assert "Topic must be a non-empty string" in resp.get_json()['error']

    # Valid update
    resp = client.put(f'/api/flashcards/{fc_id}', json={'question': 'New Q', 'answer': 'New A', 'topic': 'New T'}, headers=headers)
    assert resp.status_code == 200

    # --- POST /api/ai/generate-flashcards ---
    # Missing fields
    resp = client.post('/api/ai/generate-flashcards', json={}, headers=headers)
    assert resp.status_code == 400
    assert "plan_id and topic are required" in resp.get_json()['error']

    # plan_id not integer
    resp = client.post('/api/ai/generate-flashcards', json={'plan_id': 'abc', 'topic': 'T'}, headers=headers)
    assert resp.status_code == 400
    assert "plan_id must be an integer" in resp.get_json()['error']

    # topic empty
    resp = client.post('/api/ai/generate-flashcards', json={'plan_id': plan_id, 'topic': '  '}, headers=headers)
    assert resp.status_code == 400
    assert "Topic must be a non-empty string" in resp.get_json()['error']

    # topic too long (> 255)
    resp = client.post('/api/ai/generate-flashcards', json={'plan_id': plan_id, 'topic': 'T' * 256}, headers=headers)
    assert resp.status_code == 400
    assert "Topic must be a non-empty string" in resp.get_json()['error']

    # num_cards not integer
    resp = client.post('/api/ai/generate-flashcards', json={'plan_id': plan_id, 'topic': 'T', 'num_cards': 'abc'}, headers=headers)
    assert resp.status_code == 400
    assert "num_cards must be an integer" in resp.get_json()['error']

    # num_cards out of bounds (too low)
    resp = client.post('/api/ai/generate-flashcards', json={'plan_id': plan_id, 'topic': 'T', 'num_cards': 0}, headers=headers)
    assert resp.status_code == 400
    assert "num_cards must be between 1 and 10" in resp.get_json()['error']

    # num_cards out of bounds (too high)
    resp = client.post('/api/ai/generate-flashcards', json={'plan_id': plan_id, 'topic': 'T', 'num_cards': 11}, headers=headers)
    assert resp.status_code == 400
    assert "num_cards must be between 1 and 10" in resp.get_json()['error']
