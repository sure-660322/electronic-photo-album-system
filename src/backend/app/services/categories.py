"""相册类别字典的读取与维护。"""
from psycopg.errors import ForeignKeyViolation, RestrictViolation, UniqueViolation
from sqlalchemy import Insert, Update, delete, insert, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..errors import ApiError
from ..models import Category


class CategoryService:
    def list_categories(self, session: Session) -> list[Category]:
        return list(session.scalars(select(Category).order_by(Category.id.asc())))

    def create(self, session: Session, name: str) -> Category:
        return self._save(session, insert(Category).values(name=name))

    def update(self, session: Session, category_id: int, name: str) -> Category:
        statement = update(Category).where(Category.id == category_id).values(name=name)
        return self._save(session, statement)

    def delete(self, session: Session, category_id: int) -> None:
        # PostgreSQL 的外键限制在删除时检查引用，也能处理并发创建或改类的相册。
        statement = delete(Category).where(Category.id == category_id).returning(Category.id)
        try:
            deleted_id = session.scalar(statement)
            if deleted_id is None:
                raise ApiError(404, "CATEGORY_NOT_FOUND", "该类别已不存在")
            session.commit()
        except IntegrityError as exc:
            session.rollback()
            error = exc.orig
            if (
                isinstance(error, (ForeignKeyViolation, RestrictViolation))
                and error.diag.constraint_name == "albums_category_id_fkey"
            ):
                raise ApiError(409, "CATEGORY_IN_USE", "该类别下仍有相册，无法删除") from exc
            raise

    def _save(self, session: Session, statement: Insert | Update) -> Category:
        try:
            category = session.scalar(statement.returning(Category))
            if category is None:
                raise ApiError(404, "CATEGORY_NOT_FOUND", "该类别已不存在")
            session.commit()
        except IntegrityError as exc:
            session.rollback()
            if isinstance(exc.orig, UniqueViolation):
                raise ApiError(409, "CATEGORY_NAME_TAKEN", "类别名称已存在", field="name") from exc
            raise
        return category
