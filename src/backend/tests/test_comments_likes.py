"""评论与点赞集成测试（#40）：双账号验收 + 异常分支。"""
import io
import random
import string
import uuid

import pytest
from httpx import ASGITransport, AsyncClient
from PIL import Image
from sqlalchemy import select

from app.db import SessionLocal
from app.main import app
from app.models import Album, Photo, User
from app.seed import run_seed
from tests.test_main_flow import _cleanup_users, _png_bytes, _random_username


@pytest.fixture(scope="session", autouse=True)
def _seed():
    run_seed()


@pytest.fixture
async def pair(client):
    """A、B 两个临时账号，共享一张 A 上传的公开照片。"""
    created = []
    album_id = None
    photo_id = None

    async def make(prefix: str) -> AsyncClient:
        username = _random_username(prefix)
        password = "pass-word-123"
        response = await client.post(
            "/api/auth/register",
            json={
                "username": username,
                "password": password,
                "password_confirmation": password,
                "email": f"{username}@example.com",
            },
        )
        assert response.status_code == 201, response.text
        ac = AsyncClient(transport=ASGITransport(app=app), base_url="http://test")
        login = await ac.post(
            "/api/auth/login", json={"username": username, "password": password}
        )
        assert login.status_code == 200
        created.append((username, ac))
        return ac

    a = await make("ca")
    b = await make("cb")

    category_id = (await a.get("/api/categories")).json()["items"][0]["id"]
    album = (
        await a.post(
            "/api/albums",
            json={"name": "评论验收", "category_id": category_id, "visibility": "public"},
        )
    ).json()
    album_id = album["id"]
    photo = (
        await a.post(
            f"/api/albums/{album_id}/photos",
            files={"file": ("p.png", _png_bytes(80, 60), "image/png")},
            data={"upload_id": str(uuid.uuid4())},
        )
    ).json()
    photo_id = photo["id"]

    yield a, b, album_id, photo_id

    for _, ac in created:
        await ac.aclose()
    _cleanup_users([username for username, _ in created])


async def test_comment_and_like_flow(client: AsyncClient, pair):
    a, b, album_id, photo_id = pair

    # A 发表评论 + 点赞
    resp = await a.post(
        f"/api/photos/{photo_id}/comments", json={"body": "  这张拍得真不错  "}
    )
    assert resp.status_code == 201, resp.text
    comment = resp.json()
    assert comment["body"] == "这张拍得真不错"  # 去除首尾空白
    assert comment["author"]["username"] == (await a.get("/api/auth/me")).json()["username"]

    resp = await a.put(f"/api/photos/{photo_id}/like", json={"liked": True})
    assert resp.status_code == 200
    assert resp.json() == {"liked": True, "like_count": 1}

    # 刷新后状态仍在
    detail = (await a.get(f"/api/photos/{photo_id}")).json()
    assert [c["id"] for c in detail["comments"]] == [comment["id"]]
    assert detail["like"] == {"liked": True, "like_count": 1}

    # B 能看到 A 的评论；B 的点赞状态独立
    detail_b = (await b.get(f"/api/photos/{photo_id}")).json()
    assert [c["id"] for c in detail_b["comments"]] == [comment["id"]]
    assert detail_b["like"] == {"liked": False, "like_count": 1}
    resp = await b.put(f"/api/photos/{photo_id}/like", json={"liked": True})
    assert resp.json() == {"liked": True, "like_count": 2}
    # A 的状态不受 B 影响
    resp = await a.put(f"/api/photos/{photo_id}/like", json={"liked": True})
    assert resp.json() == {"liked": True, "like_count": 2}  # 重复点赞幂等

    # B 无法删除 A 的评论
    resp = await b.delete(f"/api/photos/{photo_id}/comments/{comment['id']}")
    assert resp.status_code == 403
    assert resp.json()["error"]["code"] == "COMMENT_NOT_OWNED"

    # B 取消点赞；A 删除自己的评论并取消点赞
    resp = await b.put(f"/api/photos/{photo_id}/like", json={"liked": False})
    assert resp.json() == {"liked": False, "like_count": 1}
    resp = await a.delete(f"/api/photos/{photo_id}/comments/{comment['id']}")
    assert resp.status_code == 204
    resp = await a.put(f"/api/photos/{photo_id}/like", json={"liked": False})
    assert resp.json() == {"liked": False, "like_count": 0}

    # 与服务端一致
    detail = (await a.get(f"/api/photos/{photo_id}")).json()
    assert detail["comments"] == []
    assert detail["like"] == {"liked": False, "like_count": 0}
    detail_b = (await b.get(f"/api/photos/{photo_id}")).json()
    assert detail_b["like"] == {"liked": False, "like_count": 0}


async def test_comment_ordering_and_photo_switch(client: AsyncClient, pair):
    a, b, album_id, photo_id = pair
    second = (
        await a.post(
            f"/api/albums/{album_id}/photos",
            files={"file": ("q.png", _png_bytes(70, 50), "image/png")},
            data={"upload_id": str(uuid.uuid4())},
        )
    ).json()

    await a.post(f"/api/photos/{photo_id}/comments", json={"body": "第一条"})
    await a.post(f"/api/photos/{photo_id}/comments", json={"body": "第二条"})
    await b.post(f"/api/photos/{second['id']}/comments", json={"body": "另一张的评论"})

    detail = (await a.get(f"/api/photos/{photo_id}")).json()
    bodies = [c["body"] for c in detail["comments"]]
    assert bodies == ["第二条", "第一条"]  # 最新在顶部
    # 切换照片时评论与照片对应
    detail2 = (await a.get(f"/api/photos/{second['id']}")).json()
    assert [c["body"] for c in detail2["comments"]] == ["另一张的评论"]


async def test_comment_validation(client: AsyncClient, pair):
    a, _, _, photo_id = pair

    resp = await a.post(f"/api/photos/{photo_id}/comments", json={"body": "   "})
    assert resp.status_code == 422
    assert resp.json()["error"]["field"] == "body"

    resp = await a.post(
        f"/api/photos/{photo_id}/comments", json={"body": "长" * 201}
    )
    assert resp.status_code == 422
    assert resp.json()["error"]["field"] == "body"

    resp = await a.post(
        f"/api/photos/{photo_id}/comments", json={"body": "x" * 200}
    )
    assert resp.status_code == 201  # 恰好 200 字通过


async def test_comment_and_like_access_control(client: AsyncClient, pair):
    a, b, album_id, photo_id = pair

    # 未登录
    resp = await client.post(f"/api/photos/{photo_id}/comments", json={"body": "x"})
    assert resp.status_code == 401
    resp = await client.put(f"/api/photos/{photo_id}/like", json={"liked": True})
    assert resp.status_code == 401

    # 改私有后 B 无法评论/点赞/删除
    await a.put(
        f"/api/albums/{album_id}",
        json={
            "name": "评论验收",
            "category_id": (await a.get("/api/categories")).json()["items"][0]["id"],
            "visibility": "private",
            "version": 1,
        },
    )
    resp = await b.post(f"/api/photos/{photo_id}/comments", json={"body": "x"})
    assert resp.status_code == 404
    resp = await b.put(f"/api/photos/{photo_id}/like", json={"liked": True})
    assert resp.status_code == 404
    resp = await b.delete(f"/api/photos/{photo_id}/comments/999")
    assert resp.status_code == 404

    # 不在这张照片下的评论 → COMMENT_NOT_FOUND
    resp = await a.delete(f"/api/photos/{photo_id}/comments/99999")
    assert resp.status_code == 404
    assert resp.json()["error"]["code"] == "COMMENT_NOT_FOUND"

    # liked 非布尔
    resp = await a.put(f"/api/photos/{photo_id}/like", json={"liked": "yes"})
    assert resp.status_code == 422
