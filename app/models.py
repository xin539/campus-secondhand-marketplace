from datetime import datetime, timezone

from flask_login import UserMixin
from sqlalchemy import and_, or_
from sqlalchemy.ext.hybrid import hybrid_property
from werkzeug.security import check_password_hash, generate_password_hash

from app import db


def utc_now():
    """Return a naive UTC datetime compatible with MySQL DATETIME and SQLite."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


CATEGORIES = ("教材", "电子产品", "生活用品", "运动户外", "服饰箱包", "美妆个护", "兴趣爱好", "其他")
FOR_SALE = "在售"
UNLISTED = "下架"
PRODUCT_STATUSES = (FOR_SALE, "已售", UNLISTED)


def contains_text(keyword, *columns):
    pattern = "%" + keyword.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
    return or_(*(column.ilike(pattern, escape="\\") for column in columns))


class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(32), unique=True, nullable=False, index=True)
    display_name = db.Column(db.String(40), nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    is_admin = db.Column(db.Boolean, nullable=False, default=False, server_default="0")
    is_suspended = db.Column(db.Boolean, nullable=False, default=False, server_default="0")
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)

    products = db.relationship("Product", back_populates="seller", cascade="all, delete-orphan")
    favorites = db.relationship("Favorite", back_populates="user", cascade="all, delete-orphan")
    messages = db.relationship("Message", back_populates="author", cascade="all, delete-orphan")

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    @property
    def is_active(self):
        return not self.is_suspended


class Product(db.Model):
    __tablename__ = "products"

    id = db.Column(db.Integer, primary_key=True)
    seller_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = db.Column(db.String(100), nullable=False, index=True)
    description = db.Column(db.Text, nullable=False)
    category = db.Column(db.String(30), nullable=False, index=True)
    price = db.Column(db.Numeric(10, 2), nullable=False)
    status = db.Column(db.String(12), nullable=False, default=FOR_SALE, index=True)
    admin_hidden = db.Column(db.Boolean, nullable=False, default=False, server_default="0")
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now, index=True)

    seller = db.relationship("User", back_populates="products")
    images = db.relationship("ProductImage", back_populates="product", cascade="all, delete-orphan", order_by="ProductImage.position")
    favorites = db.relationship("Favorite", back_populates="product", cascade="all, delete-orphan")
    messages = db.relationship("Message", back_populates="product", cascade="all, delete-orphan")

    @hybrid_property
    def is_public(self):
        return self.status != UNLISTED and not self.admin_hidden and not self.seller.is_suspended

    @is_public.expression
    def is_public(cls):
        return and_(cls.status != UNLISTED, cls.admin_hidden.is_(False),
                    cls.seller.has(User.is_suspended.is_(False)))


class ProductImage(db.Model):
    __tablename__ = "product_images"

    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True)
    filename = db.Column(db.String(180), nullable=False, unique=True)
    position = db.Column(db.SmallInteger, nullable=False, default=0)
    product = db.relationship("Product", back_populates="images")


class Favorite(db.Model):
    __tablename__ = "favorites"
    __table_args__ = (db.UniqueConstraint("user_id", "product_id", name="uq_favorite_user_product"),)

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    product_id = db.Column(db.Integer, db.ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)
    user = db.relationship("User", back_populates="favorites")
    product = db.relationship("Product", back_populates="favorites")


class Message(db.Model):
    __tablename__ = "messages"

    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True)
    author_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    parent_id = db.Column(db.Integer, db.ForeignKey("messages.id", ondelete="CASCADE"), nullable=True, index=True)
    content = db.Column(db.String(500), nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now, index=True)

    product = db.relationship("Product", back_populates="messages")
    author = db.relationship("User", back_populates="messages")
    parent = db.relationship("Message", remote_side=[id], back_populates="replies")
    replies = db.relationship("Message", back_populates="parent", cascade="all, delete-orphan", order_by="Message.created_at")


class AdminLog(db.Model):
    __tablename__ = "admin_logs"
    id = db.Column(db.Integer, primary_key=True)
    admin_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    action = db.Column(db.String(40), nullable=False)
    target = db.Column(db.String(160), nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now, index=True)
    admin = db.relationship("User")
