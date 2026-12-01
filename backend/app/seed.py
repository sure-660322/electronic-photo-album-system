"""可重复执行的初始化：预置类别、演示账号与演示相册数据。

用法（在 backend/ 目录、激活虚拟环境后）：
    python -m app.seed

已有类别、账号、相册与照片不会被改动或重复插入，重复执行安全。
账号密码取自 .env 的 ALBUM_DEMO_PASSWORD / ALBUM_ADMIN_PASSWORD；
示例图片取自仓库 demo_photos/，运行时生成的原图与缩略图写入本机 uploads/。
"""
import uuid
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert

from .config import REPO_ROOT
from .db import SessionLocal
from .models import Album, Category, Photo, User
from .security import hash_password
from .services.photos import PhotoService

PRESET_CATEGORIES = ["风景", "人物", "生活", "旅行"]

DEMO_ACCOUNTS = [
    # (用户名, 邮箱, 角色, 密码配置项)
    ("demo_a", "demo_a@example.com", "member", "demo"),
    ("demo_b", "demo_b@example.com", "member", "demo"),
    ("demo_c", "demo_c@example.com", "member", "demo"),
    ("demo_d", "demo_d@example.com", "member", "demo"),
    ("demo_e", "demo_e@example.com", "member", "demo"),
    ("admin", "admin@example.com", "admin", "admin"),
]

# 演示相册：photos_prefix 对应 demo_photos/ 中的文件名前缀。
DEMO_ALBUMS = [
    ("demo_a", "晨光海岸", "风景", "public", "demo_a_coast_morning"),
    ("demo_a", "周末手记", "生活", "private", "demo_a_weekend_notes"),
    ("demo_c", "山野徒步", "旅行", "public", "demo_c_mountain_hike"),
    ("demo_c", "未整理的胶片", "生活", "private", "demo_c_film_drafts"),
    ("demo_d", "街头人像", "人物", "public", "demo_d_street_portraits"),
    ("demo_d", "家人照片", "人物", "private", "demo_d_family_album"),
    ("demo_e", "城市夜景", "风景", "public", "demo_e_city_nights"),
    ("demo_e", "草稿与试验", "风景", "private", "demo_e_sketches"),
]

DEMO_PHOTOS_DIR = REPO_ROOT / "demo_photos"


def _upload_seed_namespace() -> uuid.UUID:
    return uuid.uuid5(uuid.NAMESPACE_URL, "electronic-photo-album:demo")


def run_seed() -> None:
    from .config import get_settings

    settings = get_settings()
    passwords = {
        "demo": settings.album_demo_password,
        "admin": settings.album_admin_password,
    }

    with SessionLocal() as session:
        for name in PRESET_CATEGORIES:
            session.execute(
                pg_insert(Category)
                .values(name=name)
                .on_conflict_do_nothing(index_elements=["name"])
            )
        for username, email, role, password_key in DEMO_ACCOUNTS:
            session.execute(
                pg_insert(User)
                .values(
                    username=username,
                    email=email,
                    password_hash=hash_password(passwords[password_key]),
                    role=role,
                )
                .on_conflict_do_nothing(index_elements=["username"])
            )
        session.commit()

        categories = list(session.scalars(select(Category).order_by(Category.id)))
        users = list(session.scalars(select(User).order_by(User.id)))
        print(f"预置类别 {len(categories)} 个：{'、'.join(c.name for c in categories)}")
        print(
            "演示账号："
            + "、".join(
                f"{u.username}({u.role})" for u in users
                if u.username in {row[0] for row in DEMO_ACCOUNTS}
            )
        )

        _seed_demo_content(session)


def _seed_demo_content(session) -> None:
    """写入演示相册与照片；按 owner+name、album+uploader+upload_id 幂等。"""
    service = PhotoService()
    user_by_name = {
        u.username: u for u in session.scalars(select(User))
    }
    category_by_name = {c.name: c for c in session.scalars(select(Category))}

    created_albums = 0
    created_photos = 0
    for username, album_name, category_name, visibility, prefix in DEMO_ALBUMS:
        user = user_by_name.get(username)
        category = category_by_name.get(category_name)
        if user is None or category is None:
            continue

        album = session.scalar(
            select(Album).where(Album.owner_id == user.id, Album.name == album_name)
        )
        if album is None:
            album = Album(
                owner_id=user.id,
                category_id=category.id,
                name=album_name,
                visibility=visibility,
            )
            session.add(album)
            session.commit()
            created_albums += 1

        files = sorted(DEMO_PHOTOS_DIR.glob(f"{prefix}_*.jpg"))
        for file in files:
            # 确定性上传标识：同一文件重复导入命中既有记录，不会新增照片。
            upload_id = uuid.uuid5(
                _upload_seed_namespace(), f"{username}:{album_name}:{file.name}"
            )
            exists = session.scalar(
                select(Photo.id).where(
                    Photo.album_id == album.id,
                    Photo.uploader_id == user.id,
                    Photo.upload_id == upload_id,
                )
            )
            if exists is not None:
                continue
            service.upload(session, user, album.id, file.read_bytes(), upload_id)
            created_photos += 1

    total_albums = len(
        list(
            session.scalars(
                select(Album.id).where(
                    Album.owner_id.in_([u.id for u in user_by_name.values()])
                )
            )
        )
    )
    print(f"演示相册：新建 {created_albums} 本，共 {total_albums} 本；本次新导入照片 {created_photos} 张")


if __name__ == "__main__":
    run_seed()
