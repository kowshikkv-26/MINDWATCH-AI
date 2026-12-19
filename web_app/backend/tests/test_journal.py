import pytest

def get_auth_headers(client, email="test@example.com"):
    client.post(
        "/api/auth/register",
        json={"name": "Test User", "email": email, "password": "password123"}
    )
    login_response = client.post(
        "/api/auth/login",
        data={"username": email, "password": "password123"}
    )
    token = login_response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}

def test_create_journal(client):
    headers = get_auth_headers(client)
    response = client.post(
        "/api/journal",
        json={"text": "Today I felt really good about my progress."},
        headers=headers
    )
    assert response.status_code == 200
    data = response.json()
    assert data["text"] == "Today I felt really good about my progress."
    assert "id" in data

def test_create_journal_empty_text(client):
    headers = get_auth_headers(client)
    response = client.post(
        "/api/journal",
        json={"text": "   "},
        headers=headers
    )
    assert response.status_code == 400

def test_get_journals(client):
    headers = get_auth_headers(client)
    # Create a couple of journals
    client.post("/api/journal", json={"text": "Entry 1"}, headers=headers)
    client.post("/api/journal", json={"text": "Entry 2"}, headers=headers)
    
    response = client.get("/api/journal", headers=headers)
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 2
    assert data[0]["text"] == "Entry 2" # Descending order

def test_update_journal(client):
    headers = get_auth_headers(client)
    create_resp = client.post("/api/journal", json={"text": "Entry 1"}, headers=headers)
    entry_id = create_resp.json()["id"]
    
    update_resp = client.put(f"/api/journal/{entry_id}", json={"text": "Updated Entry 1"}, headers=headers)
    assert update_resp.status_code == 200
    assert update_resp.json()["text"] == "Updated Entry 1"
    assert len(update_resp.json()["analyses"]) == 1

def test_delete_journal(client):
    headers = get_auth_headers(client)
    create_resp = client.post("/api/journal", json={"text": "Entry 1"}, headers=headers)
    entry_id = create_resp.json()["id"]
    
    delete_resp = client.delete(f"/api/journal/{entry_id}", headers=headers)
    assert delete_resp.status_code == 204
    
    get_resp = client.get(f"/api/journal/{entry_id}", headers=headers)
    assert get_resp.status_code == 404

def test_cross_user_isolation(client):
    headers_user1 = get_auth_headers(client, "user1@example.com")
    headers_user2 = get_auth_headers(client, "user2@example.com")
    
    # User 1 creates an entry
    create_resp = client.post("/api/journal", json={"text": "User 1 Secret"}, headers=headers_user1)
    entry_id = create_resp.json()["id"]
    
    # User 2 tries to read it
    read_resp = client.get(f"/api/journal/{entry_id}", headers=headers_user2)
    assert read_resp.status_code == 404 # Not found because it belongs to user 1
    
    # User 2 tries to update it
    update_resp = client.put(f"/api/journal/{entry_id}", json={"text": "Hacked"}, headers=headers_user2)
    assert update_resp.status_code == 404
    
    # User 2 tries to delete it
    delete_resp = client.delete(f"/api/journal/{entry_id}", headers=headers_user2)
    assert delete_resp.status_code == 404
