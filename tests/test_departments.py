from fastapi.testclient import TestClient


def test_department_tree_and_employees(client: TestClient) -> None:
    root = client.post("/departments/", json={"name": " Engineering "}).json()
    backend = client.post("/departments/", json={"name": "Backend", "parent_id": root["id"]}).json()
    platform = client.post("/departments/", json={"name": "Platform", "parent_id": backend["id"]}).json()

    employee_response = client.post(
        f"/departments/{backend['id']}/employees/",
        json={"full_name": "Ada Lovelace", "position": "Developer"},
    )

    assert employee_response.status_code == 201
    response = client.get(f"/departments/{root['id']}?depth=2")

    assert response.status_code == 200
    body = response.json()
    assert body["department"]["name"] == "Engineering"
    assert body["children"][0]["name"] == "Backend"
    assert body["children"][0]["employees"][0]["full_name"] == "Ada Lovelace"
    assert body["children"][0]["children"][0]["id"] == platform["id"]


def test_duplicate_department_name_under_same_parent_returns_conflict(client: TestClient) -> None:
    root = client.post("/departments/", json={"name": "Engineering"}).json()
    first = client.post("/departments/", json={"name": "Backend", "parent_id": root["id"]})
    duplicate = client.post("/departments/", json={"name": " Backend ", "parent_id": root["id"]})

    assert first.status_code == 201
    assert duplicate.status_code == 409


def test_cannot_move_department_into_own_subtree(client: TestClient) -> None:
    root = client.post("/departments/", json={"name": "Engineering"}).json()
    backend = client.post("/departments/", json={"name": "Backend", "parent_id": root["id"]}).json()

    response = client.patch(f"/departments/{root['id']}", json={"parent_id": backend["id"]})

    assert response.status_code == 409


def test_reassign_delete_moves_subtree_employees_then_deletes_subtree(client: TestClient) -> None:
    root = client.post("/departments/", json={"name": "Engineering"}).json()
    backend = client.post("/departments/", json={"name": "Backend", "parent_id": root["id"]}).json()
    platform = client.post("/departments/", json={"name": "Platform", "parent_id": backend["id"]}).json()
    hr = client.post("/departments/", json={"name": "HR"}).json()

    client.post(f"/departments/{backend['id']}/employees/", json={"full_name": "Grace Hopper", "position": "Lead"})
    client.post(f"/departments/{platform['id']}/employees/", json={"full_name": "Alan Turing", "position": "Engineer"})

    response = client.delete(
        f"/departments/{backend['id']}",
        params={"mode": "reassign", "reassign_to_department_id": hr["id"]},
    )

    assert response.status_code == 204
    assert client.get(f"/departments/{backend['id']}").status_code == 404
    hr_body = client.get(f"/departments/{hr['id']}").json()
    assert {employee["full_name"] for employee in hr_body["employees"]} == {"Grace Hopper", "Alan Turing"}

