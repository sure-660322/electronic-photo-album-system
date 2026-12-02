"""评论服务：发表与删除本人评论（公共设计约定 · 评论与点赞）。"""
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from ..errors import ApiError
from ..models import Comment, Photo, User
from .albums import AlbumAccessPolicy


class CommentService:
    def __init__(self, policy: AlbumAccessPolicy | None = None):
        self.policy = policy or AlbumAccessPolicy()

    def create(self, session: Session, actor: User, photo_id: int, body: str) -> Comment:
        body = body.strip()
        if not 1 <= len(body) <= 200:
            raise ApiError(422, "VALIDATION_ERROR", "评论需为 1–200 个字符", field="body")
        photo = self._require_photo(session, actor, photo_id)
        comment = Comment(photo_id=photo.id, user_id=actor.id, body=body)
        session.add(comment)
        session.commit()
        session.refresh(comment)
        return comment

    def delete(self, session: Session, actor: User, photo_id: int, comment_id: int) -> None:
        self._require_photo(session, actor, photo_id)
        comment = session.scalar(
            select(Comment).where(
                Comment.id == comment_id, Comment.photo_id == photo_id
            )
        )
        if comment is None:
            raise ApiError(404, "COMMENT_NOT_FOUND", "目标评论不在指定照片下")
        if comment.user_id != actor.id:
            raise ApiError(403, "COMMENT_NOT_OWNED", "只能删除本人的评论")
        session.delete(comment)
        session.commit()

    def _require_photo(self, session: Session, actor: User, photo_id: int) -> Photo:
        photo = session.scalar(select(Photo).where(Photo.id == photo_id))
        if photo is None:
            raise ApiError(404, "PHOTO_UNAVAILABLE", "照片不可访问")
        self.policy.require_visible(session, actor, photo.album_id)
        return photo
