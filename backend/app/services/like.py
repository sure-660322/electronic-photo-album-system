"""点赞服务：按期望状态写入本人点赞记录，同一次查询返回总数与本人状态。"""
from sqlalchemy import delete, func, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from ..errors import ApiError
from ..models import Photo, PhotoLike, User
from ..schemas import LikeStateOut
from .albums import AlbumAccessPolicy


class LikeService:
    def __init__(self, policy: AlbumAccessPolicy | None = None):
        self.policy = policy or AlbumAccessPolicy()

    def set_liked(self, session: Session, actor: User, photo_id: int, liked: bool) -> LikeStateOut:
        photo = session.scalar(select(Photo).where(Photo.id == photo_id))
        if photo is None:
            raise ApiError(404, "PHOTO_UNAVAILABLE", "照片不可访问")
        self.policy.require_visible(session, actor, photo.album_id)

        if liked:
            # 已存在时保留原记录：重复点赞保持相同状态。
            session.execute(
                pg_insert(PhotoLike)
                .values(user_id=actor.id, photo_id=photo.id)
                .on_conflict_do_nothing()
            )
        else:
            session.execute(
                delete(PhotoLike).where(
                    PhotoLike.user_id == actor.id, PhotoLike.photo_id == photo.id
                )
            )
        session.commit()
        return self.state(session, actor, photo.id)

    @staticmethod
    def state(session: Session, actor: User, photo_id: int) -> LikeStateOut:
        count_all, count_mine = session.execute(
            select(
                func.count(),
                func.count().filter(PhotoLike.user_id == actor.id),
            ).where(PhotoLike.photo_id == photo_id)
        ).one()
        return LikeStateOut(liked=count_mine > 0, like_count=count_all)
