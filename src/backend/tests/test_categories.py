"""管理员类别维护与相册类别字典的集成测试。"""
import asyncio
import uuid

import pytest
from sqlalchemy import delete

from app.db import SessionLocal
from app.models import Category, User
from app.routers.albums import service as album_service
from app.security import SESSION_COOKIE, issue_token
from tests.test_main_flow import _cleanup_users, _new_session_client, users


@pytest.fixture
async def category_admin():
    prefix = f"类别验收{uuid.uuid4().hex[:8]}"
    username = f"admin_{uuid.uuid4().hex[:8]}"
    with SessionLocal() as session:
        account = User(
            username=username, email=f"{username}@example.com", password_hash="unused", role="admin"
        )
        session.add(account)
        session.commit()
        token = issue_token(account.id)

    async with _new_session_client() as admin:
        admin.cookies.set(SESSION_COOKIE, token)
        try:
            yield admin, prefix
        finally:
            _cleanup_users([username])
            with SessionLocal() as session:
                session.execute(delete(Category).where(Category.name.startswith(prefix)))
                session.commit()


@pytest.fixture
async def category_member(category_admin, users):
    # 先清理普通用户创建的相册，再清理测试类别。
    return await users("cat")


async def test_category_dictionary_and_album_references(category_admin, category_member):
    admin, prefix = category_admin
    member = category_member
    response = await admin.post("/api/categories", json={"name": f"  {prefix}原名  "})
    assert response.status_code == 201, response.text
    category = response.json()
    assert category["name"] == f"{prefix}原名"
    category_path = f"/api/categories/{category['id']}"
    assert category in (await member.get("/api/categories")).json()["items"]

    response = await member.post("/api/albums", json={
        "name": "类别引用验收", "category_id": category["id"], "visibility": "private",
    })
    assert response.status_code == 201, response.text
    album_path = f"/api/albums/{response.json()['id']}"

    new_name = f"{prefix}新名"
    response = await admin.put(category_path, json={"name": new_name})
    assert response.status_code == 200, response.text
    renamed = {"id": category["id"], "name": new_name}
    assert response.json() == renamed
    assert renamed in (await member.get("/api/categories")).json()["items"]
    assert (await member.get(album_path)).json()["category"] == renamed

    response = await admin.delete(category_path)
    assert response.status_code == 409, response.text
    assert response.json()["error"]["code"] == "CATEGORY_IN_USE"
    assert (await member.get(album_path)).json()["category"] == renamed

    response = await admin.post("/api/categories", json={"name": f"{prefix}备用"})
    assert response.status_code == 201, response.text
    response = await member.put(album_path, json={
        "name": "类别引用验收", "category_id": response.json()["id"],
        "visibility": "private", "version": 1,
    })
    assert response.status_code == 200, response.text
    assert (await admin.delete(category_path)).status_code == 204
    assert renamed not in (await member.get("/api/categories")).json()["items"]

    for response in (await admin.delete(category_path), await admin.put(category_path, json={"name": new_name})):
        assert response.status_code == 404, response.text
        assert response.json()["error"]["code"] == "CATEGORY_NOT_FOUND"


async def test_category_name_validation(category_admin):
    admin, prefix = category_admin
    name = prefix + "景" * (50 - len(prefix))
    response = await admin.post("/api/categories", json={"name": name})
    assert response.status_code == 201, response.text
    category_path = f"/api/categories/{response.json()['id']}"
    other = (await admin.post("/api/categories", json={"name": f"{prefix}另一项"})).json()
    assert (await admin.put(category_path, json={"name": name})).status_code == 200

    for invalid in ("   ", name + "景", f"{prefix}\x00", None):
        for response in (
            await admin.post("/api/categories", json={"name": invalid}),
            await admin.put(category_path, json={"name": invalid}),
        ):
            assert response.status_code == 422, response.text
            assert response.json()["error"]["field"] == "name"

    for response in (
        await admin.post("/api/categories", json={"name": f"  {name}  "}),
        await admin.put(f"/api/categories/{other['id']}", json={"name": name}),
    ):
        assert response.status_code == 409, response.text
        assert response.json()["error"]["code"] == "CATEGORY_NAME_TAKEN"
        assert response.json()["error"]["field"] == "name"


async def test_category_permissions(client, category_admin, category_member):
    admin, prefix = category_admin
    assert (await client.get("/api/categories")).status_code == 401
    assert (await category_member.get("/api/categories")).status_code == 200
    for method, path, data in (
        ("POST", "/api/categories", {"json": {"name": prefix}}),
        ("PUT", "/api/categories/1", {"json": {"name": prefix}}),
        ("DELETE", "/api/categories/1", {}),
    ):
        response = await client.request(method, path, **data)
        assert response.status_code == 401
        response = await category_member.request(method, path, **data)
        assert response.status_code == 403
        assert response.json()["error"]["code"] == "ROLE_FORBIDDEN"
        response = await admin.request(method, path, headers={"Origin": "https://example.com"}, **data)
        assert response.status_code == 403
        assert response.json()["error"]["code"] == "ORIGIN_FORBIDDEN"


async def test_concurrent_category_creation_rejects_duplicate(category_admin):
    admin, name = category_admin
    responses = await asyncio.gather(
        admin.post("/api/categories", json={"name": name}),
        admin.post("/api/categories", json={"name": name}),
    )
    assert sorted(response.status_code for response in responses) == [201, 409]
    items = (await admin.get("/api/categories")).json()["items"]
    assert sum(item["name"] == name for item in items) == 1


async def test_album_update_when_category_is_deleted(category_admin, category_member, monkeypatch):
    admin, prefix = category_admin
    member = category_member
    original = (await admin.post("/api/categories", json={"name": f"{prefix}原类别"})).json()
    replacement = (await admin.post("/api/categories", json={"name": f"{prefix}新类别"})).json()
    album = (await member.post("/api/albums", json={
        "name": "改类验收", "category_id": original["id"], "visibility": "private",
    })).json()

    require_category = album_service._require_category

    def delete_after_check(session, category_id):
        require_category(session, category_id)
        with SessionLocal() as other_session:
            other_session.execute(delete(Category).where(Category.id == category_id))
            other_session.commit()

    monkeypatch.setattr(album_service, "_require_category", delete_after_check)
    album_path = f"/api/albums/{album['id']}"
    response = await member.put(album_path, json={
        "name": album["name"], "category_id": replacement["id"],
        "visibility": album["visibility"], "version": album["version"],
    })
    assert response.status_code == 409, response.text
    assert response.json()["error"]["code"] == "CATEGORY_UNAVAILABLE"
    assert (await member.get(album_path)).json() == album
