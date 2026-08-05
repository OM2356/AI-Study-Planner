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

    # Register user and get JWT token
    resp = client.post('/api/register', json={'username': 'flashuser', 'email': 'flash@example.com', 'password': 'password123'})
    assert resp.status_code == 201
    token = resp.get_json()['token']
    headers = {'Authorization': f'Bearer {token}'}

    # Generate a study plan
    resp = client.post('/api/generate-plan', json={'subject': 'DSA', 'days': 3, 'hours': 2, 'level': 'Beginner'}, headers=headers)
    assert resp.status_code == 201
    plan_id = resp.get_json()['id']

    # --- Test POST /api/flashcards ---

    # 1. Missing required fields
    resp = client.post('/api/flashcards', json={'plan_id': plan_id, 'question': 'What?'}, headers=headers)
    assert resp.status_code == 400
    assert "Missing required fields" in resp.get_json()['error']

    # 2. Invalid plan_id type
    resp = client.post('/api/flashcards', json={'plan_id': 'abc', 'question': 'Q', 'answer': 'A', 'topic': 'T'}, headers=headers)
    assert resp.status_code == 400
    assert "plan_id must be an integer" in resp.get_json()['error']

    # 3. Invalid types (not string)
    resp = client.post('/api/flashcards', json={'plan_id': plan_id, 'question': 123, 'answer': 'A', 'topic': 'T'}, headers=headers)
    assert resp.status_code == 400
    assert "Question, answer, and topic must be strings" in resp.get_json()['error']

    # 4. Fields cannot be empty or whitespace
    resp = client.post('/api/flashcards', json={'plan_id': plan_id, 'question': '   ', 'answer': 'A', 'topic': 'T'}, headers=headers)
    assert resp.status_code == 400
    assert "Fields cannot be empty or only whitespace" in resp.get_json()['error']

    # 5. Question/Answer too long (> 2000)
    resp = client.post('/api/flashcards', json={'plan_id': plan_id, 'question': 'a' * 2001, 'answer': 'A', 'topic': 'T'}, headers=headers)
    assert resp.status_code == 400
    assert "Question and answer must be 2000 characters or less" in resp.get_json()['error']

    # 6. Topic too long (> 255)
    resp = client.post('/api/flashcards', json={'plan_id': plan_id, 'question': 'Q', 'answer': 'A', 'topic': 't' * 256}, headers=headers)
    assert resp.status_code == 400
    assert "Topic must be 255 characters or less" in resp.get_json()['error']

    # 7. Valid flashcard creation
    resp = client.post('/api/flashcards', json={'plan_id': plan_id, 'question': 'Q', 'answer': 'A', 'topic': 'T'}, headers=headers)
    assert resp.status_code == 201
    flashcard_id = resp.get_json()['id']

    # --- Test PUT /api/flashcards/<flashcard_id> ---

    # 8. Invalid types in PUT
    resp = client.put(f'/api/flashcards/{flashcard_id}', json={'question': 123}, headers=headers)
    assert resp.status_code == 400
    assert "Question, answer, and topic must be strings" in resp.get_json()['error']

    # 9. Fields cannot be empty or whitespace in PUT
    resp = client.put(f'/api/flashcards/{flashcard_id}', json={'answer': '   '}, headers=headers)
    assert resp.status_code == 400
    assert "Fields cannot be empty or only whitespace" in resp.get_json()['error']

    # 10. Question too long in PUT
    resp = client.put(f'/api/flashcards/{flashcard_id}', json={'question': 'a' * 2001}, headers=headers)
    assert resp.status_code == 400
    assert "Question and answer must be 2000 characters or less" in resp.get_json()['error']

    # 11. Topic too long in PUT
    resp = client.put(f'/api/flashcards/{flashcard_id}', json={'topic': 't' * 256}, headers=headers)
    assert resp.status_code == 400
    assert "Topic must be 255 characters or less" in resp.get_json()['error']

    # 12. Valid PUT update
    resp = client.put(f'/api/flashcards/{flashcard_id}', json={'question': 'New Q', 'answer': 'New A', 'topic': 'New T'}, headers=headers)
    assert resp.status_code == 200
    assert resp.get_json()['question'] == 'New Q'

    # --- Test POST /api/ai/generate-flashcards ---

    # 13. Missing required fields in AI generation
    resp = client.post('/api/ai/generate-flashcards', json={'plan_id': plan_id}, headers=headers)
    assert resp.status_code == 400
    assert "plan_id and topic are required" in resp.get_json()['error']

    # 14. Invalid plan_id in AI generation
    resp = client.post('/api/ai/generate-flashcards', json={'plan_id': 'abc', 'topic': 'T'}, headers=headers)
    assert resp.status_code == 400
    assert "plan_id must be an integer" in resp.get_json()['error']

    # 15. Invalid topic type in AI generation
    resp = client.post('/api/ai/generate-flashcards', json={'plan_id': plan_id, 'topic': 123}, headers=headers)
    assert resp.status_code == 400
    assert "Topic must be a string" in resp.get_json()['error']

    # 16. Empty topic in AI generation
    resp = client.post('/api/ai/generate-flashcards', json={'plan_id': plan_id, 'topic': '   '}, headers=headers)
    assert resp.status_code == 400
    assert "Topic cannot be empty" in resp.get_json()['error']

    # 17. Topic too long in AI generation
    resp = client.post('/api/ai/generate-flashcards', json={'plan_id': plan_id, 'topic': 'a' * 256}, headers=headers)
    assert resp.status_code == 400
    assert "Topic must be 255 characters or less" in resp.get_json()['error']

    # 18. Invalid num_cards type in AI generation
    resp = client.post('/api/ai/generate-flashcards', json={'plan_id': plan_id, 'topic': 'T', 'num_cards': 'abc'}, headers=headers)
    assert resp.status_code == 400
    assert "num_cards must be an integer" in resp.get_json()['error']

    # 19. Invalid num_cards value (0) in AI generation
    resp = client.post('/api/ai/generate-flashcards', json={'plan_id': plan_id, 'topic': 'T', 'num_cards': 0}, headers=headers)
    assert resp.status_code == 400
    assert "num_cards must be between 1 and 10" in resp.get_json()['error']

    # 20. Invalid num_cards value (11) in AI generation
    resp = client.post('/api/ai/generate-flashcards', json={'plan_id': plan_id, 'topic': 'T', 'num_cards': 11}, headers=headers)
    assert resp.status_code == 400
    assert "num_cards must be between 1 and 10" in resp.get_json()['error']
