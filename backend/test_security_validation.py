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


def test_registration_password_length_limit():
    app = create_app()
    app.config['TESTING'] = True
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'

    with app.app_context():
        db.create_all()

    client = app.test_client()

    # Password > 128 chars should fail
    long_password = "a" * 129
    resp = client.post('/api/register', json={
        'username': 'testuser',
        'email': 'test@example.com',
        'password': long_password
    })
    assert resp.status_code == 400
    assert "Password must be between 8 and 128 characters" in resp.get_json()['error']


def test_login_password_length_limit():
    app = create_app()
    app.config['TESTING'] = True
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'

    with app.app_context():
        db.create_all()

    client = app.test_client()

    # Password > 128 chars should fail
    long_password = "a" * 129
    resp = client.post('/api/login', json={
        'username': 'testuser',
        'password': long_password
    })
    assert resp.status_code == 401
    assert "Invalid credentials" in resp.get_json()['error']


def test_generate_plan_validation():
    app = create_app()
    app.config['TESTING'] = True
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'

    with app.app_context():
        db.create_all()

    client = app.test_client()

    # 1. Register a user to get a token
    reg_resp = client.post('/api/register', json={
        'username': 'testuser',
        'email': 'test@example.com',
        'password': 'password123'
    })
    assert reg_resp.status_code == 201
    token = reg_resp.get_json()['token']
    headers = {'Authorization': f'Bearer {token}'}

    # 2. Test valid plan generation (using fallback mock data)
    resp = client.post('/api/generate-plan', headers=headers, json={
        'subject': 'Math',
        'days': 5,
        'hours': 2,
        'level': 'Beginner'
    })
    assert resp.status_code == 201

    # 3. Test invalid subject (too long)
    resp = client.post('/api/generate-plan', headers=headers, json={
        'subject': 'a' * 101,
        'days': 5,
        'hours': 2,
        'level': 'Beginner'
    })
    assert resp.status_code == 400

    # 4. Test invalid level (too long)
    resp = client.post('/api/generate-plan', headers=headers, json={
        'subject': 'Math',
        'days': 5,
        'hours': 2,
        'level': 'a' * 51
    })
    assert resp.status_code == 400

    # 5. Test days < 1
    resp = client.post('/api/generate-plan', headers=headers, json={
        'subject': 'Math',
        'days': 0,
        'hours': 2,
        'level': 'Beginner'
    })
    assert resp.status_code == 400

    # 6. Test days > 365 (DoS vector)
    resp = client.post('/api/generate-plan', headers=headers, json={
        'subject': 'Math',
        'days': 366,
        'hours': 2,
        'level': 'Beginner'
    })
    assert resp.status_code == 400

    # 7. Test hours < 0.1
    resp = client.post('/api/generate-plan', headers=headers, json={
        'subject': 'Math',
        'days': 5,
        'hours': 0.05,
        'level': 'Beginner'
    })
    assert resp.status_code == 400

    # 8. Test hours > 24.0
    resp = client.post('/api/generate-plan', headers=headers, json={
        'subject': 'Math',
        'days': 5,
        'hours': 25.0,
        'level': 'Beginner'
    })
    assert resp.status_code == 400
