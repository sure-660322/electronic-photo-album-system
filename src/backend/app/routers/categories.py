"""类别路由：登录用户可读取类别，管理员可添加、修改和删除。"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..deps import check_write_origin, get_current_user, get_db, require_admin
from ..models import User
from ..schemas import CategoryIn, CategoryOut
from ..services.categories import CategoryService

router = APIRouter(prefix="/categories", tags=["categories"])
service = CategoryService()


@router.get("", dependencies=[Depends(get_current_user)])
def list_categories(
    session: Session = Depends(get_db),
):
    items = service.list_categories(session)
    return {"items": [CategoryOut(id=c.id, name=c.name) for c in items]}


@router.post(
    "", status_code=201, dependencies=[Depends(check_write_origin), Depends(require_admin)],
)
def create_category(data: CategoryIn, session: Session = Depends(get_db)) -> CategoryOut:
    category = service.create(session, data.name)
    return CategoryOut(id=category.id, name=category.name)


@router.put("/{category_id}", dependencies=[Depends(check_write_origin), Depends(require_admin)])
def update_category(
    category_id: int, data: CategoryIn, session: Session = Depends(get_db),
) -> CategoryOut:
    category = service.update(session, category_id, data.name)
    return CategoryOut(id=category.id, name=category.name)


@router.delete(
    "/{category_id}", status_code=204,
    dependencies=[Depends(check_write_origin), Depends(require_admin)],
)
def delete_category(category_id: int, session: Session = Depends(get_db)) -> None:
    service.delete(session, category_id)
