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


def test_flashcard_validation():
    app = create_app()
    app.config['TESTING'] = True
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'

    with app.app_context():
        db.create_all()

    client = app.test_client()

    # Register user to get JWT token
    resp = client.post('/api/register', json={'username': 'flashuser', 'email': 'flash@example.com', 'password': 'password123'})
    assert resp.status_code == 201
    token = resp.get_json()['token']
    headers = {'Authorization': f'Bearer {token}'}

    # Generate a study plan to link flashcards
    resp = client.post('/api/generate-plan', json={'subject': 'DSA', 'days': 7, 'hours': 2, 'level': 'Beginner'}, headers=headers)
    assert resp.status_code == 201
    plan_id = resp.get_json()['id']

    # Test 1: Missing required fields
    resp = client.post('/api/flashcards', json={'plan_id': plan_id, 'question': 'What?'}, headers=headers)
    assert resp.status_code == 400
    assert "Missing required fields" in resp.get_json()['error']

    # Test 2: Invalid plan_id (not an integer)
    resp = client.post('/api/flashcards', json={'plan_id': 'abc', 'question': 'What?', 'answer': 'That!', 'topic': 'Trees'}, headers=headers)
    assert resp.status_code == 400
    assert "Plan ID must be an integer" in resp.get_json()['error']

    # Test 3: Invalid question type (integer)
    resp = client.post('/api/flashcards', json={'plan_id': plan_id, 'question': 123, 'answer': 'That!', 'topic': 'Trees'}, headers=headers)
    assert resp.status_code == 400
    assert "Question must be a non-empty string under 2000 characters" in resp.get_json()['error']

    # Test 4: Blank question
    resp = client.post('/api/flashcards', json={'plan_id': plan_id, 'question': '   ', 'answer': 'That!', 'topic': 'Trees'}, headers=headers)
    assert resp.status_code == 400
    assert "Question must be a non-empty string under 2000 characters" in resp.get_json()['error']

    # Test 5: Question too long (> 2000 characters)
    resp = client.post('/api/flashcards', json={'plan_id': plan_id, 'question': 'A' * 2001, 'answer': 'That!', 'topic': 'Trees'}, headers=headers)
    assert resp.status_code == 400
    assert "Question must be a non-empty string under 2000 characters" in resp.get_json()['error']

    # Test 6: Answer too long (> 2000 characters)
    resp = client.post('/api/flashcards', json={'plan_id': plan_id, 'question': 'What?', 'answer': 'B' * 2001, 'topic': 'Trees'}, headers=headers)
    assert resp.status_code == 400
    assert "Answer must be a non-empty string under 2000 characters" in resp.get_json()['error']

    # Test 7: Topic too long (> 255 characters)
    resp = client.post('/api/flashcards', json={'plan_id': plan_id, 'question': 'What?', 'answer': 'That!', 'topic': 'C' * 256}, headers=headers)
    assert resp.status_code == 400
    assert "Topic must be a non-empty string under 255 characters" in resp.get_json()['error']

    # Test 8: Valid flashcard creation
    resp = client.post('/api/flashcards', json={'plan_id': plan_id, 'question': 'What is BST?', 'answer': 'Binary Search Tree', 'topic': 'Trees'}, headers=headers)
    assert resp.status_code == 201
    flashcard_id = resp.get_json()['id']

    # Test 9: Valid flashcard update
    resp = client.put(f'/api/flashcards/{flashcard_id}', json={'question': 'What is Binary Search Tree?', 'answer': 'BST definition', 'topic': 'BST Topic'}, headers=headers)
    assert resp.status_code == 200
    updated_card = resp.get_json()
    assert updated_card['question'] == 'What is Binary Search Tree?'
    assert updated_card['answer'] == 'BST definition'
    assert updated_card['topic'] == 'BST Topic'

    # Test 10: Invalid update (topic too long)
    resp = client.put(f'/api/flashcards/{flashcard_id}', json={'topic': 'X' * 256}, headers=headers)
    assert resp.status_code == 400
    assert "Topic must be a non-empty string under 255 characters" in resp.get_json()['error']

    # Test 11: Invalid update (blank question)
    resp = client.put(f'/api/flashcards/{flashcard_id}', json={'question': ' '}, headers=headers)
    assert resp.status_code == 400
    assert "Question must be a non-empty string under 2000 characters" in resp.get_json()['error']
