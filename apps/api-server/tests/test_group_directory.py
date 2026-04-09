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
            "group_name": "测试-C端显卡群",
            "segment": "C",
            "category_label": "GPU",
            "qr_code_url": "https://cdn.example.com/qr/c-gpu.png",
            "sort_order": 90,
            "is_enabled": True,
            "notes": "测试新增",
        },
    )
    created_entry = create_response.json()
    update_response = client.put(
        f"/api/v1/bot-ops/group-directory/{created_entry['entry_id']}",
        json={
            "group_name": "测试-C端显卡群",
            "segment": "C",
            "category_label": "GPU",
            "qr_code_url": "https://cdn.example.com/qr/c-gpu-v2.png",
            "sort_order": 5,
            "is_enabled": False,
            "notes": "更新后停用",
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


def test_public_group_directory_page_renders_enabled_entries_only() -> None:
    app = create_app()
    client = TestClient(app)

    response = client.get("/directory/groups")

    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert "需求群导航" in response.text
    assert "B端需求群" in response.text
    assert "C端需求群" in response.text
    assert "服务器处理器需求群" in response.text
