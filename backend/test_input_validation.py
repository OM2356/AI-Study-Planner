import os
import sys
import pytest

# Add parent directory to path to import app and models
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

from app import create_app
from models import db, User

@pytest.fixture
def client():
    # Set FLASK_ENV to testing so we use the SQLite memory database config
    os.environ['FLASK_ENV'] = 'testing'
    app = create_app()
    app.config['TESTING'] = True

    with app.app_context():
        db.create_all()
        yield app.test_client()
        db.drop_all()

def test_missing_fields(client):
    """Test register endpoint fails with missing fields"""
    # Missing username
    resp = client.post('/api/register', json={'email': 'test@example.com', 'password': 'password123'})
    assert resp.status_code == 400
    assert resp.json['error'] == 'Missing fields'

def test_invalid_usernames(client):
    """Test register endpoint rejects invalid usernames"""
    # Too short username
    resp = client.post('/api/register', json={'username': 'ab', 'email': 'test@example.com', 'password': 'password123'})
    assert resp.status_code == 400
    assert 'Username must be between 3 and 30 characters' in resp.json['error']

    # Too long username
    resp = client.post('/api/register', json={'username': 'a' * 31, 'email': 'test@example.com', 'password': 'password123'})
    assert resp.status_code == 400
    assert 'Username must be between 3 and 30 characters' in resp.json['error']

    # Invalid characters in username
    resp = client.post('/api/register', json={'username': 'user!@#', 'email': 'test@example.com', 'password': 'password123'})
    assert resp.status_code == 400
    assert 'Username can only contain alphanumeric characters' in resp.json['error']

def test_invalid_emails(client):
    """Test register endpoint rejects invalid emails"""
    # Too long email
    resp = client.post('/api/register', json={'username': 'user123', 'email': 'a' * 115 + '@example.com', 'password': 'password123'})
    assert resp.status_code == 400
    assert 'Email address cannot exceed 120 characters' in resp.json['error']

    # Invalid format email
    resp = client.post('/api/register', json={'username': 'user123', 'email': 'not-an-email', 'password': 'password123'})
    assert resp.status_code == 400
    assert 'Invalid email address format' in resp.json['error']

def test_invalid_passwords(client):
    """Test register endpoint rejects invalid passwords"""
    # Too short password
    resp = client.post('/api/register', json={'username': 'user123', 'email': 'test@example.com', 'password': '12345'})
    assert resp.status_code == 400
    assert 'Password must be at least 6 characters' in resp.json['error']

    # Too long password (DoS protection check)
    resp = client.post('/api/register', json={'username': 'user123', 'email': 'test@example.com', 'password': 'a' * 129})
    assert resp.status_code == 400
    assert 'Password cannot exceed 128 characters' in resp.json['error']

def test_valid_registration_and_headers(client):
    """Test that a valid registration succeeds and contains security headers"""
    resp = client.post('/api/register', json={
        'username': 'secure_user',
        'email': 'secure@example.com',
        'password': 'strong_password_123'
    })
    assert resp.status_code == 201
    assert resp.json['message'] == 'User created successfully'

    # Assert security headers are present
    assert resp.headers.get('X-Frame-Options') == 'DENY'
    assert resp.headers.get('X-Content-Type-Options') == 'nosniff'
    assert resp.headers.get('X-XSS-Protection') == '1; mode=block'
    assert resp.headers.get('Referrer-Policy') == 'no-referrer'
