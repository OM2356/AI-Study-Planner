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
    assert "Password must be at least 8 characters long" in resp.get_json()['error']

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

def test_generate_plan_validation():
    app = create_app()
    app.config['TESTING'] = True
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'

    with app.app_context():
        db.create_all()

    client = app.test_client()

    # 1. Register a user to get a valid token
    register_data = {
        'username': 'testplanuser',
        'email': 'testplan@example.com',
        'password': 'password123'
    }
    resp = client.post('/api/register', json=register_data)
    assert resp.status_code == 201
    token = resp.get_json()['token']
    headers = {'Authorization': f'Bearer {token}'}

    # 2. Test generating plan with valid inputs
    resp = client.post('/api/generate-plan', json={
        'subject': 'Python Security',
        'days': 10,
        'hours': 2.5,
        'level': 'Intermediate'
    }, headers=headers)
    assert resp.status_code == 201

    # 3. Test invalid subject (too long)
    resp = client.post('/api/generate-plan', json={
        'subject': 'A' * 101,
        'days': 10,
        'hours': 2.5,
        'level': 'Intermediate'
    }, headers=headers)
    assert resp.status_code == 400
    assert "Subject must be a string between 1 and 100 characters" in resp.get_json()['error']

    # 4. Test invalid level (too long)
    resp = client.post('/api/generate-plan', json={
        'subject': 'Python Security',
        'days': 10,
        'hours': 2.5,
        'level': 'B' * 51
    }, headers=headers)
    assert resp.status_code == 400
    assert "Level must be a string between 1 and 50 characters" in resp.get_json()['error']

    # 5. Test days out of bounds (less than 1)
    resp = client.post('/api/generate-plan', json={
        'subject': 'Python Security',
        'days': 0,
        'hours': 2.5,
        'level': 'Intermediate'
    }, headers=headers)
    assert resp.status_code == 400
    assert "Days must be between 1 and 365" in resp.get_json()['error']

    # 6. Test days out of bounds (greater than 365)
    resp = client.post('/api/generate-plan', json={
        'subject': 'Python Security',
        'days': 366,
        'hours': 2.5,
        'level': 'Intermediate'
    }, headers=headers)
    assert resp.status_code == 400
    assert "Days must be between 1 and 365" in resp.get_json()['error']

    # 7. Test invalid days type
    resp = client.post('/api/generate-plan', json={
        'subject': 'Python Security',
        'days': 'invalid_day_value',
        'hours': 2.5,
        'level': 'Intermediate'
    }, headers=headers)
    assert resp.status_code == 400
    assert "Days must be a valid integer" in resp.get_json()['error']

    # 8. Test hours out of bounds (less than 0.1)
    resp = client.post('/api/generate-plan', json={
        'subject': 'Python Security',
        'days': 10,
        'hours': 0.05,
        'level': 'Intermediate'
    }, headers=headers)
    assert resp.status_code == 400
    assert "Hours must be between 0.1 and 24.0" in resp.get_json()['error']

    # 9. Test hours out of bounds (greater than 24.0)
    resp = client.post('/api/generate-plan', json={
        'subject': 'Python Security',
        'days': 10,
        'hours': 24.5,
        'level': 'Intermediate'
    }, headers=headers)
    assert resp.status_code == 400
    assert "Hours must be between 0.1 and 24.0" in resp.get_json()['error']

    # 10. Test invalid hours type
    resp = client.post('/api/generate-plan', json={
        'subject': 'Python Security',
        'days': 10,
        'hours': 'invalid_hour_value',
        'level': 'Intermediate'
    }, headers=headers)
    assert resp.status_code == 400
    assert "Hours must be a valid number" in resp.get_json()['error']
