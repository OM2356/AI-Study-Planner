import json
import jwt
from datetime import datetime, timedelta
import pytest
from app import create_app
from models import db, User, StudyPlan, Flashcard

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

    # Test 5: Valid registration
    resp = client.post('/api/register', json={'username': 'testuser', 'email': 'test@example.com', 'password': 'password123'})
    assert resp.status_code == 201

    # Test 6: Duplicate username
    resp = client.post('/api/register', json={'username': 'testuser', 'email': 'other@example.com', 'password': 'password123'})
    assert resp.status_code == 400
    assert "Username already exists" in resp.get_json()['error']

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

def test_extended_security_validations():
    app = create_app()
    app.config['TESTING'] = True
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'

    with app.app_context():
        db.create_all()
        # Seed a user for authentication tests
        user = User(username="testuser_new", email="test_new@example.com", is_active=True)
        user.set_password("password123")
        db.session.add(user)
        db.session.commit()
        user_id = user.id

    client = app.test_client()

    # Generate token
    token = jwt.encode(
        {
            "user_id": user_id,
            "exp": datetime.utcnow() + timedelta(days=7),
        },
        app.config["SECRET_KEY"],
        algorithm="HS256",
    )
    headers = {"Authorization": f"Bearer {token}"}

    # 1. Registration password too long (> 128 characters)
    resp = client.post('/api/register', json={
        'username': 'longpassuser',
        'email': 'longpass@example.com',
        'password': 'a' * 129
    })
    assert resp.status_code == 400
    assert "Password must be between 8 and 128 characters long" in resp.get_json()['error']

    # 2. Registration email too long (> 120 characters)
    resp = client.post('/api/register', json={
        'username': 'longemailuser',
        'email': 'a' * 115 + '@example.com', # 127 characters
        'password': 'password123'
    })
    assert resp.status_code == 400
    assert "Invalid email address format" in resp.get_json()['error']

    # 3. Login with password too long (> 128 characters)
    resp = client.post('/api/login', json={
        'username': 'testuser_new',
        'password': 'a' * 129
    })
    assert resp.status_code == 401
    assert "Invalid credentials" in resp.get_json()['error']

    # 4. Generate plan validation
    # Subject too long
    resp = client.post('/api/generate-plan', headers=headers, json={
        'subject': 'a' * 101,
        'days': 7,
        'hours': 2,
        'level': 'Beginner'
    })
    assert resp.status_code == 400
    assert "Subject must be between 1 and 100 characters long" in resp.get_json()['error']

    # Days too large
    resp = client.post('/api/generate-plan', headers=headers, json={
        'subject': 'DSA',
        'days': 31,
        'hours': 2,
        'level': 'Beginner'
    })
    assert resp.status_code == 400
    assert "Days must be between 1 and 30" in resp.get_json()['error']

    # Days not an integer
    resp = client.post('/api/generate-plan', headers=headers, json={
        'subject': 'DSA',
        'days': 'not_int',
        'hours': 2,
        'level': 'Beginner'
    })
    assert resp.status_code == 400
    assert "Days must be a valid integer" in resp.get_json()['error']

    # Hours too large
    resp = client.post('/api/generate-plan', headers=headers, json={
        'subject': 'DSA',
        'days': 7,
        'hours': 25,
        'level': 'Beginner'
    })
    assert resp.status_code == 400
    assert "Hours must be between 0.1 and 24" in resp.get_json()['error']

    # Invalid level
    resp = client.post('/api/generate-plan', headers=headers, json={
        'subject': 'DSA',
        'days': 7,
        'hours': 2,
        'level': 'Expert'
    })
    assert resp.status_code == 400
    assert "Invalid level" in resp.get_json()['error']

    # 5. Flashcards validation
    # Create a plan to associate the flashcard with
    with app.app_context():
        plan = StudyPlan(
            user_id=user_id,
            subject="DSA",
            level="Beginner",
            days=7,
            hours_per_day=2.0,
            plan_data=[],
            completion_percentage=0
        )
        db.session.add(plan)
        db.session.commit()
        plan_id = plan.id

    # Question too long
    resp = client.post('/api/flashcards', headers=headers, json={
        'plan_id': plan_id,
        'question': 'q' * 1001,
        'answer': 'valid answer',
        'topic': 'valid topic'
    })
    assert resp.status_code == 400
    assert "Question must be between 1 and 1000 characters" in resp.get_json()['error']

    # Topic too long
    resp = client.post('/api/flashcards', headers=headers, json={
        'plan_id': plan_id,
        'question': 'valid question',
        'answer': 'valid answer',
        'topic': 't' * 256
    })
    assert resp.status_code == 400
    assert "Topic must be between 1 and 255 characters" in resp.get_json()['error']
