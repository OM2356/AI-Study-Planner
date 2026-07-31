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

    # Test 5: Valid registration
    resp = client.post('/api/register', json={'username': 'testuser', 'email': 'test@example.com', 'password': 'password123'})
    assert resp.status_code == 201

    # Test 6: Duplicate username
    resp = client.post('/api/register', json={'username': 'testuser', 'email': 'other@example.com', 'password': 'password123'})
    assert resp.status_code == 400
    assert "Username already exists" in resp.get_json()['error']

    # Test 7: Invalid password (too long)
    resp = client.post('/api/register', json={'username': 'testuser2', 'email': 'test2@example.com', 'password': 'a' * 129})
    assert resp.status_code == 400
    assert "Password must be between 8 and 128 characters long" in resp.get_json()['error']

def test_login_validation():
    app = create_app()
    app.config['TESTING'] = True
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'

    with app.app_context():
        db.create_all()

    client = app.test_client()

    # Create a user to test login with
    client.post('/api/register', json={'username': 'testuser', 'email': 'test@example.com', 'password': 'password123'})

    # Test 1: Missing fields
    resp = client.post('/api/login', json={})
    assert resp.status_code == 400
    assert "Missing username or password" in resp.get_json()['error']

    # Test 2: Invalid username format (too long)
    resp = client.post('/api/login', json={'username': 'a' * 31, 'password': 'password123'})
    assert resp.status_code == 400
    assert "Invalid username format" in resp.get_json()['error']

    # Test 3: Invalid password format (too long)
    resp = client.post('/api/login', json={'username': 'testuser', 'password': 'a' * 129})
    assert resp.status_code == 400
    assert "Invalid password format" in resp.get_json()['error']

    # Test 4: Invalid types (e.g. integer username)
    resp = client.post('/api/login', json={'username': 123, 'password': 'password123'})
    assert resp.status_code == 400
    assert "Invalid username format" in resp.get_json()['error']

    # Test 5: Valid login
    resp = client.post('/api/login', json={'username': 'testuser', 'password': 'password123'})
    assert resp.status_code == 200
    assert "token" in resp.get_json()

def test_generate_plan_validation():
    app = create_app()
    app.config['TESTING'] = True
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'

    with app.app_context():
        db.create_all()

    client = app.test_client()

    # Register and login to get JWT token
    resp = client.post('/api/register', json={'username': 'testuser', 'email': 'test@example.com', 'password': 'password123'})
    assert resp.status_code == 201
    token = resp.get_json()['token']
    headers = {'Authorization': f'Bearer {token}'}

    # Test 1: Invalid subject (too long)
    resp = client.post('/api/generate-plan', headers=headers, json={'subject': 'a' * 101, 'days': 7, 'hours': 2, 'level': 'Beginner'})
    assert resp.status_code == 400
    assert "Subject must be a non-empty string under 100 characters" in resp.get_json()['error']

    # Test 2: Invalid level (too long)
    resp = client.post('/api/generate-plan', headers=headers, json={'subject': 'DSA', 'days': 7, 'hours': 2, 'level': 'a' * 51})
    assert resp.status_code == 400
    assert "Invalid level format" in resp.get_json()['error']

    # Test 3: Invalid days (too large)
    resp = client.post('/api/generate-plan', headers=headers, json={'subject': 'DSA', 'days': 366, 'hours': 2, 'level': 'Beginner'})
    assert resp.status_code == 400
    assert "Days must be an integer between 1 and 365" in resp.get_json()['error']

    # Test 4: Invalid days (negative/zero)
    resp = client.post('/api/generate-plan', headers=headers, json={'subject': 'DSA', 'days': 0, 'hours': 2, 'level': 'Beginner'})
    assert resp.status_code == 400
    assert "Days must be an integer between 1 and 365" in resp.get_json()['error']

    # Test 5: Invalid days (type boolean)
    resp = client.post('/api/generate-plan', headers=headers, json={'subject': 'DSA', 'days': True, 'hours': 2, 'level': 'Beginner'})
    assert resp.status_code == 400
    assert "Days must be an integer between 1 and 365" in resp.get_json()['error']

    # Test 6: Invalid hours (too large)
    resp = client.post('/api/generate-plan', headers=headers, json={'subject': 'DSA', 'days': 7, 'hours': 24.1, 'level': 'Beginner'})
    assert resp.status_code == 400
    assert "Hours per day must be a number between 0.1 and 24.0" in resp.get_json()['error']

    # Test 7: Invalid hours (too small)
    resp = client.post('/api/generate-plan', headers=headers, json={'subject': 'DSA', 'days': 7, 'hours': 0, 'level': 'Beginner'})
    assert resp.status_code == 400
    assert "Hours per day must be a number between 0.1 and 24.0" in resp.get_json()['error']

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
