import pytest
import os
from app import app as flask_app
from models import init_db

@pytest.fixture
def client():
    flask_app.config['TESTING'] = True
    with flask_app.test_client() as client:
        yield client
    if os.path.exists('tasks.db'):
        os.remove('tasks.db')
    init_db()

def test_register(client):
    response = client.post('/register', json={
        "email": "pytest@test.com",
        "password": "pass123",
        "name": "Pytest User"
    })
    assert response.status_code == 201

def test_register_duplicate_email(client):
    client.post('/register', json={"email": "dup@test.com", "password": "1234"})
    response = client.post('/register', json={"email": "dup@test.com", "password": "5678"})
    assert response.status_code == 400

def test_login_success(client):
    client.post('/register', json={"email": "login@test.com", "password": "mypassword"})
    response = client.post('/login', json={"email": "login@test.com", "password": "mypassword"})
    assert response.status_code == 200

def test_login_wrong_password(client):
    client.post('/register', json={"email": "wrong@test.com", "password": "correct"})
    response = client.post('/login', json={"email": "wrong@test.com", "password": "incorrect"})
    assert response.status_code == 401

def test_tasks_requires_login(client):
    response = client.get('/tasks')
    assert response.status_code == 401

def test_add_and_get_task(client):
    client.post('/register', json={"email": "taskuser@test.com", "password": "1234"})
    client.post('/login', json={"email": "taskuser@test.com", "password": "1234"})

    response = client.post('/tasks', json={"title": "Test task", "deadline": "2026-08-01"})
    assert response.status_code == 201

    response = client.get('/tasks')
    assert response.status_code == 200
    tasks = response.get_json()
    assert len(tasks) == 1
    assert tasks[0]['title'] == "Test task"

def test_progress_empty(client):
    client.post('/register', json={"email": "progress@test.com", "password": "1234"})
    client.post('/login', json={"email": "progress@test.com", "password": "1234"})

    response = client.get('/progress')
    assert response.status_code == 200
    assert response.get_json()['progress'] == 0

def test_progress_calculation(client):
    client.post('/register', json={"email": "progress2@test.com", "password": "1234"})
    client.post('/login', json={"email": "progress2@test.com", "password": "1234"})

    client.post('/tasks', json={"title": "Task 1", "deadline": "2026-08-01"})
    add_resp = client.post('/tasks', json={"title": "Task 2", "deadline": "2026-08-01"})

    tasks = client.get('/tasks').get_json()
    task_id = tasks[0]['id']
    client.put(f'/tasks/{task_id}', json={"done": True})

    response = client.get('/progress')
    data = response.get_json()
    assert data['done'] == 1
    assert data['total'] == 2
    assert data['progress'] == 50