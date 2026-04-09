from fastapi.testclient import TestClient

from app.main import create_app
from conftest import login_admin


def test_group_directory_admin_crud_and_public_listing() -> None:
    app = create_app()
    client = TestClient(app)
    login_admin(client)

    list_response = client.get("/api/v1/bot-ops/group-directory")
    create_response = client.post(
        "/api/v1/bot-ops/group-directory",
        json={
            "group_name": "test-c-segment-gpu-group",
            "segment": "C",
            "category_label": "GPU",
            "qr_code_url": "https://cdn.example.com/qr/c-gpu.png",
            "sort_order": 90,
            "is_enabled": True,
            "notes": "create",
        },
    )
    created_entry = create_response.json()
    update_response = client.put(
        f"/api/v1/bot-ops/group-directory/{created_entry['entry_id']}",
        json={
            "group_name": "test-c-segment-gpu-group",
            "segment": "C",
            "category_label": "GPU",
            "qr_code_url": "https://cdn.example.com/qr/c-gpu-v2.png",
            "sort_order": 5,
            "is_enabled": False,
            "notes": "updated-disabled",
        },
    )
    public_response = client.get("/api/v1/public/group-directory")
    delete_response = client.delete(f"/api/v1/bot-ops/group-directory/{created_entry['entry_id']}")
    final_list_response = client.get("/api/v1/bot-ops/group-directory")

    assert list_response.status_code == 200
    assert create_response.status_code == 201
    assert update_response.status_code == 200
    assert public_response.status_code == 200
    assert delete_response.status_code == 204
    assert final_list_response.status_code == 200

    assert any(item["segment"] == "B" for item in list_response.json()["items"])
    assert created_entry["qr_code_url"].endswith("c-gpu.png")
    assert update_response.json()["qr_code_url"].endswith("c-gpu-v2.png")
    assert update_response.json()["is_enabled"] is False
    assert all(item["entry_id"] != created_entry["entry_id"] for item in public_response.json()["items"])
    assert all(item["entry_id"] != created_entry["entry_id"] for item in final_list_response.json()["items"])


def test_public_group_directory_page_renders_link_list_without_qr_images() -> None:
    app = create_app()
    client = TestClient(app)

    response = client.get("/directory/groups")

    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert "/directory/groups/dir-001" in response.text
    assert "/directory/groups/dir-002" in response.text
    assert '<img src="/static/group-qr/b-cpu.jpg"' not in response.text
    assert '<img src="/static/group-qr/b-gpu.jpg"' not in response.text
    assert 'class="group-link-icon"' in response.text
    assert 'class="group-link-copy"' in response.text
    assert 'class="group-link-arrow"' in response.text


def test_public_group_directory_detail_page_renders_single_enabled_entry() -> None:
    app = create_app()
    client = TestClient(app)

    response = client.get("/directory/groups/dir-001")

    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert "/static/group-qr/b-cpu.jpg" in response.text
    assert 'href="/directory/groups"' in response.text
    assert "/static/group-qr/b-gpu.jpg" not in response.text


def test_public_group_directory_detail_page_returns_404_for_missing_or_disabled_entry() -> None:
    app = create_app()
    client = TestClient(app)
    login_admin(client)

    create_response = client.post(
        "/api/v1/bot-ops/group-directory",
        json={
            "group_name": "disabled-b-segment-group",
            "segment": "B",
            "category_label": "CPU",
            "qr_code_url": "https://cdn.example.com/qr/b-disabled.png",
            "sort_order": 120,
            "is_enabled": False,
            "notes": "disabled",
        },
    )

    missing_response = client.get("/directory/groups/not-found")
    disabled_response = client.get(f"/directory/groups/{create_response.json()['entry_id']}")

    assert create_response.status_code == 201
    assert missing_response.status_code == 404
    assert disabled_response.status_code == 404
