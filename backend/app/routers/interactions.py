"""评论与点赞路由：照片下的评论写入和点赞状态切换。"""
from fastapi import APIRouter, Depends
from pydantic import BaseModel, field_validator
from sqlalchemy.orm import Session

from ..deps import check_write_origin, get_current_user, get_db, require_member
from ..models import User
from ..schemas import CommentOut
from ..services.comment import CommentService
from ..services.like import LikeService

router = APIRouter(tags=["interactions"])
comment_service = CommentService()
like_service = LikeService()


class CommentIn(BaseModel):
    body: str

    @field_validator("body")
    @classmethod
    def check_body(cls, value):
        if not isinstance(value, str):
            raise ValueError("评论内容格式无效")
        return value


class LikeIn(BaseModel):
    liked: bool

    @field_validator("liked", mode="before")
    @classmethod
    def check_liked(cls, value):
        if not isinstance(value, bool):
            raise ValueError("liked 需为布尔值")
        return value


@router.post(
    "/photos/{photo_id}/comments",
    status_code=201,
    dependencies=[Depends(check_write_origin)],
)
def create_comment(
    photo_id: int,
    data: CommentIn,
    user: User = Depends(require_member),
    session: Session = Depends(get_db),
):
    comment = comment_service.create(session, user, photo_id, data.body)
    return CommentOut(
        id=comment.id,
        photo_id=comment.photo_id,
        author={"id": user.id, "username": user.username},
        body=comment.body,
        created_at=comment.created_at,
    )


@router.delete(
    "/photos/{photo_id}/comments/{comment_id}",
    status_code=204,
    dependencies=[Depends(check_write_origin)],
)
def delete_comment(
    photo_id: int,
    comment_id: int,
    user: User = Depends(require_member),
    session: Session = Depends(get_db),
):
    comment_service.delete(session, user, photo_id, comment_id)


@router.put(
    "/photos/{photo_id}/like",
    dependencies=[Depends(check_write_origin)],
)
def set_like(
    photo_id: int,
    data: LikeIn,
    user: User = Depends(require_member),
    session: Session = Depends(get_db),
):
    return like_service.set_liked(session, user, photo_id, data.liked)
