USER = {
    "email": "sidi@example.com",
    "first_name": "Sidi",
    "middle_name": "Mohamed",
    "last_name": "El Eyil",
    "gender": "male",
}


def test_create_user(client):
    response = client.post("/users/", json=USER)

    assert response.status_code == 201

    data = response.json()

    assert "id" in data
    assert data["email"] == "sidi@example.com"
    assert data["first_name"] == "Sidi"
    assert data["middle_name"] == "Mohamed"
    assert data["last_name"] == "El Eyil"
    assert data["gender"] == "male"


def test_create_user_duplicate_email(client):
    first = client.post("/users/", json=USER)

    second = client.post("/users/", json=USER)

    assert first.status_code == 201
    assert second.status_code == 409


def test_user_not_found(client):
    response = client.get("/users/999")

    assert response.status_code == 404


def test_user_email(client):
    response = client.post(
        "/users/",
        json={
            "email": "not-an-email",
            "first_name": "ali",
            "last_name": "omar",
            "gender": "male",
        },
    )

    assert response.status_code == 422


def test_user_update(client):
    response1 = client.post(
        "/users/",
        json={
            "email": "ali@example.com",
            "first_name": "ali",
            "last_name": "omar",
            "gender": "male",
        },
    )

    assert response1.status_code == 201
    user_id = response1.json()["id"]

    response2 = client.patch(f"/users/{user_id}", json={"last_name": "fall"})

    assert response2.status_code == 200

    data = response2.json()

    assert data["email"] == "ali@example.com"
    assert data["last_name"] == "fall"


def test_user_delete(client):
    response1 = client.post(
        "/users/",
        json={
            "email": "ali@example.com",
            "first_name": "ali",
            "last_name": "omar",
            "gender": "male",
        },
    )

    assert response1.status_code == 201
    user_id = response1.json()["id"]

    response2 = client.delete(f"/users/{user_id}")

    assert response2.status_code == 204

    response3 = client.get(f"/users/{user_id}")

    assert response3.status_code == 404


def test_list_users_respects_limit(client):
    for i in range(3):
        client.post("/users/", json={**USER, "email": f"user{i}@example.com"})

    response = client.get("/users/?limit=2")

    assert response.status_code == 200
    assert len(response.json()) == 2
