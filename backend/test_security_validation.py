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

    # Generate a plan to get a valid plan_id
    resp = client.post('/api/generate-plan', json={'subject': 'DSA', 'days': 7, 'hours': 2, 'level': 'Beginner'}, headers=headers)
    assert resp.status_code == 201
    plan_id = resp.get_json()['id']

    # --- POST /api/flashcards Tests ---

    # 1. Missing required fields
    resp = client.post('/api/flashcards', json={'plan_id': plan_id, 'question': 'What is recursion?'}, headers=headers)
    assert resp.status_code == 400
    assert "Missing required fields" in resp.get_json()['error']

    # 2. Invalid type for question
    resp = client.post('/api/flashcards', json={'plan_id': plan_id, 'question': 12345, 'answer': 'Function calling itself.', 'topic': 'Recursion'}, headers=headers)
    assert resp.status_code == 400
    assert "question must be a non-empty string" in resp.get_json()['error']

    # 3. Too long question
    resp = client.post('/api/flashcards', json={'plan_id': plan_id, 'question': 'A' * 2001, 'answer': 'Function calling itself.', 'topic': 'Recursion'}, headers=headers)
    assert resp.status_code == 400
    assert "question must be a non-empty string under 2000 characters" in resp.get_json()['error']

    # 4. Empty/whitespace question
    resp = client.post('/api/flashcards', json={'plan_id': plan_id, 'question': '   ', 'answer': 'Function calling itself.', 'topic': 'Recursion'}, headers=headers)
    assert resp.status_code == 400
    assert "question must be a non-empty string" in resp.get_json()['error']

    # 5. Invalid type for answer
    resp = client.post('/api/flashcards', json={'plan_id': plan_id, 'question': 'What is recursion?', 'answer': True, 'topic': 'Recursion'}, headers=headers)
    assert resp.status_code == 400
    assert "answer must be a non-empty string" in resp.get_json()['error']

    # 6. Too long answer
    resp = client.post('/api/flashcards', json={'plan_id': plan_id, 'question': 'What is recursion?', 'answer': 'B' * 2001, 'topic': 'Recursion'}, headers=headers)
    assert resp.status_code == 400
    assert "answer must be a non-empty string under 2000 characters" in resp.get_json()['error']

    # 7. Invalid type for topic
    resp = client.post('/api/flashcards', json={'plan_id': plan_id, 'question': 'What is recursion?', 'answer': 'Function calling itself.', 'topic': 123}, headers=headers)
    assert resp.status_code == 400
    assert "topic must be a non-empty string" in resp.get_json()['error']

    # 8. Too long topic
    resp = client.post('/api/flashcards', json={'plan_id': plan_id, 'question': 'What is recursion?', 'answer': 'Function calling itself.', 'topic': 'C' * 256}, headers=headers)
    assert resp.status_code == 400
    assert "topic must be a non-empty string under 255 characters" in resp.get_json()['error']

    # 9. Valid creation
    resp = client.post('/api/flashcards', json={'plan_id': plan_id, 'question': 'What is recursion?', 'answer': 'Function calling itself.', 'topic': 'Recursion'}, headers=headers)
    assert resp.status_code == 201
    flashcard_id = resp.get_json()['id']

    # --- PUT /api/flashcards/<flashcard_id> Tests ---

    # 10. Too long updated question
    resp = client.put(f'/api/flashcards/{flashcard_id}', json={'question': 'A' * 2001}, headers=headers)
    assert resp.status_code == 400
    assert "question must be a non-empty string under 2000 characters" in resp.get_json()['error']

    # 11. Empty/whitespace updated answer
    resp = client.put(f'/api/flashcards/{flashcard_id}', json={'answer': '   '}, headers=headers)
    assert resp.status_code == 400
    assert "answer must be a non-empty string" in resp.get_json()['error']

    # 12. Valid update
    resp = client.put(f'/api/flashcards/{flashcard_id}', json={'question': 'What is recursion updated?', 'topic': 'Recursion Updated'}, headers=headers)
    assert resp.status_code == 200
    updated_fc = resp.get_json()
    assert updated_fc['question'] == 'What is recursion updated?'
    assert updated_fc['topic'] == 'Recursion Updated'
    assert updated_fc['answer'] == 'Function calling itself.'

    # --- POST /api/ai/generate-flashcards Tests ---

    # 13. Missing plan_id or topic
    resp = client.post('/api/ai/generate-flashcards', json={'plan_id': plan_id}, headers=headers)
    assert resp.status_code == 400
    assert "plan_id and topic are required" in resp.get_json()['error']

    # 14. Invalid topic type
    resp = client.post('/api/ai/generate-flashcards', json={'plan_id': plan_id, 'topic': 999}, headers=headers)
    assert resp.status_code == 400
    assert "topic must be a non-empty string under 255 characters" in resp.get_json()['error']

    # 15. Empty/whitespace topic
    resp = client.post('/api/ai/generate-flashcards', json={'plan_id': plan_id, 'topic': '   '}, headers=headers)
    assert resp.status_code == 400
    assert "topic must be a non-empty string under 255 characters" in resp.get_json()['error']

    # 16. Too long topic
    resp = client.post('/api/ai/generate-flashcards', json={'plan_id': plan_id, 'topic': 'T' * 256}, headers=headers)
    assert resp.status_code == 400
    assert "topic must be a non-empty string under 255 characters" in resp.get_json()['error']

    # 17. Invalid num_cards type
    resp = client.post('/api/ai/generate-flashcards', json={'plan_id': plan_id, 'topic': 'Hashing', 'num_cards': 'abc'}, headers=headers)
    assert resp.status_code == 400
    assert "num_cards must be an integer" in resp.get_json()['error']

    # 18. Invalid num_cards range (too low)
    resp = client.post('/api/ai/generate-flashcards', json={'plan_id': plan_id, 'topic': 'Hashing', 'num_cards': 0}, headers=headers)
    assert resp.status_code == 400
    assert "num_cards must be between 1 and 10" in resp.get_json()['error']

    # 19. Invalid num_cards range (too high)
    resp = client.post('/api/ai/generate-flashcards', json={'plan_id': plan_id, 'topic': 'Hashing', 'num_cards': 11}, headers=headers)
    assert resp.status_code == 400
    assert "num_cards must be between 1 and 10" in resp.get_json()['error']
