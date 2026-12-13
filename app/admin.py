"""Administrator-only moderation routes."""
from functools import wraps

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from sqlalchemy import case, func
from sqlalchemy.orm import joinedload

from app import db
from app.models import PRODUCT_STATUSES, AdminLog, Message, Product, User, contains_text

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


def admin_required(view):
    @wraps(view)
    @login_required
    def wrapped(*args, **kwargs):
        if not current_user.is_admin:
            abort(403)
        return view(*args, **kwargs)
    return wrapped


@admin_bp.get("/", defaults={"section": "products"})
@admin_bp.get("/<section>")
@admin_required
def dashboard(section):
    if section not in {"products", "users", "messages", "logs"}:
        abort(404)
    keyword = request.args.get("q", "").strip()[:80]
    status = request.args.get("status", "")
    page = request.args.get("page", 1, type=int)
    page = max(1, min(page or 1, 100000))
    model, search_columns, eager_loads = {
        "products": (Product, (Product.title,), (joinedload(Product.seller),)),
        "users": (User, (User.username, User.display_name), ()),
        "messages": (Message, (Message.content,), (joinedload(Message.author), joinedload(Message.product))),
        "logs": (AdminLog, (AdminLog.target, AdminLog.action), (joinedload(AdminLog.admin),)),
    }[section]
    query = model.query.options(*eager_loads)
    if keyword:
        query = query.filter(contains_text(keyword, *search_columns))
    if section == "products":
        if status == "hidden":
            query = query.filter(Product.admin_hidden.is_(True))
        elif status in PRODUCT_STATUSES:
            query = query.filter(Product.status == status, Product.admin_hidden.is_(False))
    pagination = query.order_by(model.created_at.desc(), model.id.desc()).paginate(
        page=page, per_page=15, error_out=False,
    )
    counts = db.session.execute(db.select(
        db.select(func.count(User.id)).scalar_subquery().label("users"),
        func.count(Product.id).label("products"),
        func.count(case((Product.admin_hidden.is_(True), 1))).label("hidden"),
        db.select(func.count(Message.id)).scalar_subquery().label("messages"),
    )).one()._mapping
    return render_template("admin.html", section=section, pagination=pagination, keyword=keyword, status=status, counts=counts)


@admin_bp.post("/products/<int:product_id>/visibility")
@admin_required
def product_visibility(product_id):
    product = db.get_or_404(Product, product_id)
    action = request.form.get("action")
    if action not in {"hide", "restore"}:
        abort(400)
    product.admin_hidden = action == "hide"
    db.session.add(AdminLog(admin_id=current_user.id, action="屏蔽商品" if product.admin_hidden else "解除商品屏蔽", target=f"商品 #{product.id} {product.title}"))
    db.session.commit()
    flash("商品已屏蔽，卖家无法自行恢复展示。" if product.admin_hidden else "已解除屏蔽；商品是否显示仍取决于卖家设置的状态。", "success")
    return redirect(url_for("admin.dashboard", section="products"))


@admin_bp.post("/messages/<int:message_id>/delete")
@admin_required
def delete_message(message_id):
    message = db.get_or_404(Message, message_id)
    db.session.add(AdminLog(admin_id=current_user.id, action="删除留言及回复", target=f"留言 #{message.id} / 商品 #{message.product_id}"))
    db.session.delete(message)
    db.session.commit()
    flash("留言已删除，相关回复一并删除。", "success")
    return redirect(url_for("admin.dashboard", section="messages"))


@admin_bp.post("/users/<int:user_id>/status")
@admin_required
def user_status(user_id):
    user = db.get_or_404(User, user_id)
    if user.is_admin:
        abort(403)
    action = request.form.get("action")
    if action not in {"suspend", "restore"}:
        abort(400)
    user.is_suspended = action == "suspend"
    db.session.add(AdminLog(admin_id=current_user.id, action="停用用户" if user.is_suspended else "恢复用户", target=f"用户 #{user.id} {user.username}"))
    db.session.commit()
    flash("账号已停用，其商品暂不公开展示，已有登录将在下一次请求时失效。" if user.is_suspended else "账号已恢复，可重新登录。", "success")
    return redirect(url_for("admin.dashboard", section="users"))
