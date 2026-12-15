from tests.conftest import VALID

URL = "/api/v1/employees"


def test_list_returns_seeded_employees_with_meta(client):
    r = client.get(URL)
    assert r.status_code == 200
    body = r.json()
    assert [e["name"] for e in body["data"]] == ["John Doe", "Jane Smith", "Alice Johnson"]
    assert body["meta"] == {"page": 1, "pageSize": 20, "total": 3}


def test_list_paginates(client):
    body = client.get(URL, params={"page": 2, "pageSize": 2}).json()
    assert [e["id"] for e in body["data"]] == [3]
    assert body["meta"]["total"] == 3


def test_list_rejects_bad_paging_with_problem_details(client):
    r = client.get(URL, params={"page": 0})
    assert r.status_code == 400
    assert r.headers["content-type"].startswith("application/problem+json")
    assert client.get(URL, params={"pageSize": 101}).status_code == 400


def test_get_by_id(client):
    r = client.get(f"{URL}/1")
    assert r.status_code == 200
    assert r.json() == {
        "id": 1,
        "name": "John Doe",
        "role": "Software Engineer",
        "age": 30,
        "projects": ["Project A", "Project B"],
    }


def test_get_missing_returns_404_problem(client):
    r = client.get(f"{URL}/999")
    assert r.status_code == 404
    assert r.headers["content-type"].startswith("application/problem+json")
    assert r.json()["status"] == 404


def test_create_returns_201_with_location(client):
    r = client.post(URL, json=VALID)
    assert r.status_code == 201
    created = r.json()
    assert created["id"] == 4 and created["name"] == "Sam Lee"
    assert r.headers["location"] == "/api/v1/employees/4"
    assert client.get(f"{URL}/4").status_code == 200


def test_create_validation_errors_are_400_with_field_errors(client):
    r = client.post(URL, json={"name": "", "role": "x", "age": 5, "projects": []})
    assert r.status_code == 400
    assert set(r.json()["errors"]) == {"name", "age", "projects"}


def test_update(client):
    r = client.put(f"{URL}/2", json=VALID)
    assert r.status_code == 200
    assert r.json() == {"id": 2, **VALID}


def test_update_missing_returns_404(client):
    assert client.put(f"{URL}/999", json=VALID).status_code == 404


def test_delete(client):
    assert client.delete(f"{URL}/3").status_code == 204
    assert client.get(f"{URL}/3").status_code == 404


def test_delete_missing_returns_404(client):
    assert client.delete(f"{URL}/999").status_code == 404


def test_unversioned_path_returns_404(client):
    assert client.get("/api/employees").status_code == 404
