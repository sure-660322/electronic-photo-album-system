"""演示数据初始化测试（#41）：可重复导入 + 跨账号可见性。"""
from httpx import ASGITransport, AsyncClient
from sqlalchemy import func, select

from app.db import SessionLocal
from app.main import app
from app.models import Album, Photo, User
from app.seed import DEMO_ACCOUNTS, DEMO_ALBUMS, run_seed


def _counts() -> tuple[int, int, int]:
    with SessionLocal() as session:
        demo_names = {row[0] for row in DEMO_ACCOUNTS}
        users = session.scalar(
            select(func.count()).select_from(User).where(User.username.in_(demo_names))
        )
        albums = session.scalar(
            select(func.count()).select_from(Album).where(Album.name.in_(
                {row[1] for row in DEMO_ALBUMS}
            ))
        )
        photos = session.scalar(
            select(func.count()).select_from(Photo).where(
                Photo.uploader_id.in_(select(User.id).where(User.username.in_(demo_names)))
            )
        )
        return int(users), int(albums), int(photos)


def test_seed_is_repeatable():
    run_seed()
    before = _counts()
    run_seed()
    after = _counts()
    # 演示账号、相册、照片均不因重复导入而增加。
    assert before == after
    assert before[0] >= 5  # 5 个普通演示账号 + 管理员之外至少 5 个 member
    assert before[1] >= 8  # 8 本演示相册
    assert before[2] >= 29  # 29 张演示照片


async def test_demo_data_cross_account_visibility():
    run_seed()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        login = await ac.post(
            "/api/auth/login",
            json={"username": "demo_b", "password": "album-demo-123"},
        )
        assert login.status_code == 200

        visible = await ac.get("/api/albums")
        names = {item["name"] for item in visible.json()["items"]}
        # 他人公开相册可见
        assert {"晨光海岸", "山野徒步", "街头人像", "城市夜景"} <= names
        # 他人私有相册不可见
        assert not {"周末手记", "未整理的胶片", "家人照片", "草稿与试验"} & names

        private_ids = {}
        with SessionLocal() as session:
            for name in ("周末手记", "家人照片"):
                row = session.scalar(
                    select(Album).where(Album.name == name)
                )
                private_ids[name] = row.id
        for album_id in private_ids.values():
            resp = await ac.get(f"/api/albums/{album_id}")
            assert resp.status_code == 404
            resp = await ac.get(f"/api/albums/{album_id}/photos")
            assert resp.status_code == 404

        # 私有相册中的照片详情、缩略图、原图同样不可访问
        with SessionLocal() as session:
            photo = session.scalar(
                select(Photo)
                .join(Album, Album.id == Photo.album_id)
                .where(Album.name == "周末手记")
            )
        for path in (
            f"/api/photos/{photo.id}",
            f"/api/photos/{photo.id}/thumbnail",
            f"/api/photos/{photo.id}/original",
        ):
            resp = await ac.get(path)
            assert resp.status_code == 404, path

        # 本人（demo_a）对自己的公开与私有相册均可见
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as owner:
            await owner.post(
                "/api/auth/login",
                json={"username": "demo_a", "password": "album-demo-123"},
            )
            mine = await owner.get("/api/albums", params={"scope": "mine"})
            mine_names = {item["name"] for item in mine.json()["items"]}
            assert {"晨光海岸", "周末手记"} <= mine_names
            resp = await owner.get(f"/api/albums/{private_ids['周末手记']}")
            assert resp.status_code == 200
            resp = await owner.get(f"/api/photos/{photo.id}")
            assert resp.status_code == 200
