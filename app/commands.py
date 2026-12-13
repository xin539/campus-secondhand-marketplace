"""Local database setup, upgrades, and demonstration data commands."""
import re

import click
from flask.cli import with_appcontext
from sqlalchemy import inspect, text

from app import db
from app.models import User


@click.command("init-db")
@with_appcontext
def init_db():
    """Create missing tables."""
    db.create_all()
    click.echo("数据库表已创建。")


@click.command("seed-demo")
@with_appcontext
def seed_demo():
    """Insert demo records without overwriting existing rows."""
    from scripts.seed_demo import seed

    seed()
    click.echo("演示账号与商品数据已准备。")


@click.command("upgrade-admin")
@with_appcontext
def upgrade_admin():
    """Bring older course-project databases up to the current app schema."""
    inspector = inspect(db.engine)
    user_columns = {item["name"] for item in inspector.get_columns("users")}
    product_columns = {item["name"] for item in inspector.get_columns("products")}

    # Add the current app's display field while preserving older nickname data.
    if "display_name" not in user_columns:
        db.session.execute(text(
            "ALTER TABLE users ADD COLUMN display_name VARCHAR(40) NOT NULL DEFAULT ''"
        ))
        if "nickname" in user_columns:
            db.session.execute(text(
                "UPDATE users SET display_name = COALESCE(NULLIF(nickname, ''), username)"
            ))
        else:
            db.session.execute(text("UPDATE users SET display_name = username"))

    for column in ("is_admin", "is_suspended"):
        if column not in user_columns:
            db.session.execute(text(
                f"ALTER TABLE users ADD COLUMN {column} BOOLEAN NOT NULL DEFAULT 0"
            ))

    # The previous schema had extra required fields that this app no
    # longer writes when creating accounts or listings.
    if db.engine.dialect.name == "mysql":
        if "nickname" in user_columns:
            db.session.execute(text(
                "ALTER TABLE users MODIFY nickname VARCHAR(80) NULL"
            ))
        db.session.execute(text(
            "ALTER TABLE users MODIFY password_hash VARCHAR(255) NOT NULL"
        ))

    # Older schemas stored a category_id foreign key. Keep it and copy its
    # label into the string category field expected by the current app.
    if "category" not in product_columns:
        db.session.execute(text(
            "ALTER TABLE products ADD COLUMN category VARCHAR(30) NOT NULL DEFAULT '其他'"
        ))
        if "category_id" in product_columns and "categories" in inspector.get_table_names():
            db.session.execute(text(
                "UPDATE products p LEFT JOIN categories c ON c.id = p.category_id "
                "SET p.category = COALESCE(c.name, '其他')"
            ))

    if "admin_hidden" not in product_columns:
        db.session.execute(text(
            "ALTER TABLE products ADD COLUMN admin_hidden BOOLEAN NOT NULL DEFAULT 0"
        ))
    if db.engine.dialect.name == "mysql" and "category_id" in product_columns:
        db.session.execute(text(
            "ALTER TABLE products MODIFY category_id INTEGER NULL"
        ))

    # Translate legacy enum values and category labels used by the earlier
    # demo database into values recognized by the current marketplace.
    if db.engine.dialect.name == "mysql":
        db.session.execute(text(
            "ALTER TABLE products MODIFY status VARCHAR(12) NOT NULL DEFAULT '在售'"
        ))
    status_map = {
        "on_sale": "在售", "reserved": "下架", "sold": "已售", "removed": "下架",
    }
    for old_status, new_status in status_map.items():
        db.session.execute(text(
            "UPDATE products SET status = :new WHERE status = :old"
        ), {"new": new_status, "old": old_status})

    category_map = {
        "数码电子": "电子产品", "教材资料": "教材", "宿舍小电器": "电子产品",
        "游戏娱乐": "兴趣爱好", "衣物鞋帽": "服饰箱包", "免费赠送": "其他",
    }
    for old_category, new_category in category_map.items():
        db.session.execute(text(
            "UPDATE products SET category = :new WHERE category = :old"
        ), {"new": new_category, "old": old_category})

    db.session.commit()
    db.create_all()
    if "product_favorites" in inspector.get_table_names():
        db.session.execute(text(
            "INSERT IGNORE INTO favorites (user_id, product_id, created_at) "
            "SELECT user_id, product_id, created_at FROM product_favorites"
        ))
        db.session.commit()
    click.echo("数据库已升级到当前应用所需结构，原有数据已保留。")


@click.command("create-admin")
@click.argument("username")
@click.password_option(confirmation_prompt=True)
@with_appcontext
def create_admin(username, password):
    """Create a separate administrator account; never promote public registrations."""
    if not re.fullmatch(r"[A-Za-z0-9_]{3,32}", username) or not 8 <= len(password) <= 64:
        raise click.ClickException("账号需为 3–32 位字母、数字或下划线，密码需为 8–64 位。")
    if User.query.filter_by(username=username).first():
        raise click.ClickException("账号已存在，请使用独立的管理员账号。")
    user = User(username=username, display_name="管理员", is_admin=True)
    user.set_password(password)
    db.session.add(user)
    db.session.commit()
    click.echo(f"管理员 {username} 已创建。")


def register_commands(app):
    for command in (init_db, seed_demo, upgrade_admin, create_admin):
        app.cli.add_command(command)
