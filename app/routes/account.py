from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from sqlalchemy import func
from sqlalchemy.orm import joinedload, selectinload

from app import db
from app.models import Favorite, Message, Product, PRODUCT_STATUSES
from app.uploads import remove_uploads

account_bp = Blueprint("account", __name__)


@account_bp.get("/account", defaults={"tab": "listings"})
@account_bp.get("/account/<tab>")
@login_required
def dashboard(tab):
    if tab not in {"listings", "favorites", "messages"}:
        tab = "listings"
    queries = {
        "listings": Product.query.filter_by(seller_id=current_user.id),
        "favorites": Favorite.query.join(Favorite.product).filter(
            Favorite.user_id == current_user.id, Product.is_public,
        ),
        "messages": Message.query.join(Message.product).filter(
            Product.seller_id == current_user.id, Message.parent_id.is_(None),
        ),
    }
    options = {
        "listings": (selectinload(Product.images),),
        "favorites": (
            joinedload(Favorite.product).joinedload(Product.seller),
            joinedload(Favorite.product).selectinload(Product.images),
        ),
        "messages": (joinedload(Message.author), joinedload(Message.product)),
    }
    model = {"listings": Product, "favorites": Favorite, "messages": Message}[tab]
    entries = queries[tab].options(*options[tab]).order_by(model.created_at.desc(), model.id.desc()).all()
    other_counts = {
        name: query.statement.with_only_columns(func.count(), maintain_column_froms=True).scalar_subquery()
        for name, query in queries.items() if name != tab
    }
    counts = dict(db.session.execute(db.select(
        *(count.label(name) for name, count in other_counts.items())
    )).one()._mapping)
    counts[tab] = len(entries)
    return render_template("dashboard.html", tab=tab, entries=entries, counts=counts,
                           product_statuses=PRODUCT_STATUSES)


@account_bp.post("/account/products/<int:product_id>/status")
@login_required
def update_product_status(product_id):
    product = db.get_or_404(Product, product_id)
    if product.seller_id != current_user.id:
        abort(403)
    status = request.form.get("status", "")
    if status not in PRODUCT_STATUSES:
        abort(400)
    product.status = status
    db.session.commit()
    flash("商品状态已更新。", "success")
    return redirect(url_for("account.dashboard", tab="listings"))


@account_bp.post("/account/products/<int:product_id>/delete")
@login_required
def delete_product(product_id):
    product = db.get_or_404(Product, product_id)
    if product.seller_id != current_user.id:
        abort(403)
    filenames = [image.filename for image in product.images]
    db.session.delete(product)
    db.session.commit()
    remove_uploads(filenames)
    flash("商品已删除。", "success")
    return redirect(url_for("account.dashboard", tab="listings"))
