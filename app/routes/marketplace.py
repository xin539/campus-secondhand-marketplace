import re
from decimal import Decimal, InvalidOperation

from flask import Blueprint, abort, current_app, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from sqlalchemy import false, func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import joinedload, selectinload

from app import db
from app.forms import MessageForm, ProductForm
from app.models import CATEGORIES, FOR_SALE, Favorite, Message, Product, ProductImage, contains_text
from app.uploads import remove_uploads, validate_uploads, write_upload

marketplace_bp = Blueprint("marketplace", __name__)
MAX_STORED_PRICE = Decimal("99999999.99")


def _positive_page(raw_value):
    if raw_value is None:
        return 1
    if not re.fullmatch(r"[0-9]{1,6}", raw_value):
        return 1
    value = int(raw_value)
    return value if value > 0 else 1


def _price_filter(raw_value):
    if not raw_value:
        return None, ""
    try:
        value = Decimal(raw_value)
    except InvalidOperation:
        return None, ""
    if not value.is_finite() or value < 0:
        return None, ""
    return value, raw_value


@marketplace_bp.get("/", defaults={"page_kind": "home"})
@marketplace_bp.get("/products", defaults={"page_kind": "products"}, endpoint="product_list")
def index(page_kind):
    keyword = request.args.get("q", "").strip()[:80]
    category = request.args.get("category", "").strip()
    sort = request.args.get("sort", "latest").strip()
    if sort not in {"latest", "popular", "price_asc", "price_desc"}:
        sort = "latest"
    min_price, min_price_raw = _price_filter(request.args.get("min_price", "").strip())
    max_price, max_price_raw = _price_filter(request.args.get("max_price", "").strip())
    page = _positive_page(request.args.get("page"))
    public_listings = Product.query.filter(Product.status == FOR_SALE, Product.is_public)
    query = public_listings
    if category in CATEGORIES:
        query = query.filter(Product.category == category)
    elif category:
        category = ""
    if keyword:
        query = query.filter(contains_text(keyword, Product.title, Product.description))
    if min_price is not None:
        query = query.filter(Product.price >= min_price if min_price <= MAX_STORED_PRICE else false())
    if max_price is not None and max_price < MAX_STORED_PRICE:
        query = query.filter(Product.price <= max_price)
    if sort == "popular":
        favorite_count = db.session.query(func.count(Favorite.id)).filter(Favorite.product_id == Product.id).scalar_subquery()
        query = query.order_by(favorite_count.desc(), Product.created_at.desc(), Product.id.desc())
    elif sort == "price_asc":
        query = query.order_by(Product.price.asc(), Product.created_at.desc(), Product.id.desc())
    elif sort == "price_desc":
        query = query.order_by(Product.price.desc(), Product.created_at.desc(), Product.id.desc())
    else:
        query = query.order_by(Product.created_at.desc(), Product.id.desc())
    pagination = query.options(joinedload(Product.seller), selectinload(Product.images)).paginate(
        page=page, per_page=6 if page_kind == "home" else 12, error_out=False,
    )
    favorite_ids = set()
    if pagination.items and current_user.is_authenticated:
        favorite_ids = set(db.session.scalars(db.select(Favorite.product_id).where(
            Favorite.user_id == current_user.id,
            Favorite.product_id.in_([product.id for product in pagination.items]),
        )))
    for_sale_count = pagination.total
    if page_kind == "home" and (category or keyword or min_price is not None or max_price is not None):
        for_sale_count = public_listings.count()
    return render_template("index.html", pagination=pagination, products=pagination.items, page_kind=page_kind,
                           keyword=keyword, category=category, categories=CATEGORIES,
                           for_sale_count=for_sale_count,
                           favorite_ids=favorite_ids, sort=sort,
                           min_price=min_price_raw, max_price=max_price_raw)


@marketplace_bp.route("/products/new", methods=["GET", "POST"])
@login_required
def new_product():
    form = ProductForm()
    if request.method == "POST":
        uploads, upload_error = validate_uploads(request.files.getlist("images"))
        valid_form = form.validate_on_submit()
        if upload_error:
            flash(upload_error, "danger")
        if valid_form and not upload_error:
            product = Product(seller_id=current_user.id, title=form.title.data.strip(),
                              description=form.description.data.strip(), category=form.category.data,
                              price=Decimal(form.price.data).quantize(Decimal("0.01")))
            db.session.add(product)
            saved_paths = []
            try:
                for position, (data, extension) in enumerate(uploads):
                    filename = write_upload(data, extension, saved_paths)
                    product.images.append(ProductImage(filename=filename, position=position))
                db.session.commit()
            except Exception:
                db.session.rollback()
                current_app.logger.exception("商品发布失败")
                remove_uploads(path.name for path in saved_paths)
                flash("商品暂时无法发布，请检查数据库连接后重试。", "danger")
            else:
                flash("商品发布成功。", "success")
                return redirect(url_for("marketplace.product_detail", product_id=product.id))
    return render_template("product_form.html", form=form)


@marketplace_bp.get("/products/<int:product_id>")
def product_detail(product_id):
    product = db.get_or_404(Product, product_id, options=[joinedload(Product.seller), selectinload(Product.images)])
    is_owner = current_user.is_authenticated and product.seller_id == current_user.id
    if not product.is_public and not (is_owner or getattr(current_user, "is_admin", False)):
        abort(404)
    form = MessageForm()
    is_favorite = False
    if current_user.is_authenticated:
        is_favorite = Favorite.query.filter_by(user_id=current_user.id, product_id=product.id).first() is not None
    main_messages = Message.query.options(
        joinedload(Message.author),
        selectinload(Message.replies).joinedload(Message.author),
    ).filter_by(product_id=product.id, parent_id=None).order_by(Message.created_at.desc()).all()
    reply_forms = {}
    if is_owner:
        reply_forms = {message.id: MessageForm(prefix=f"reply-{message.id}")
                       for message in main_messages if not message.replies}
    return render_template("detail.html", product=product, form=form,
                           reply_forms=reply_forms, main_messages=main_messages, is_favorite=is_favorite)


@marketplace_bp.post("/products/<int:product_id>/favorite")
@login_required
def add_favorite(product_id):
    product = db.get_or_404(Product, product_id)
    if not product.is_public:
        abort(404)
    existing = Favorite.query.filter_by(user_id=current_user.id, product_id=product.id).first()
    if existing:
        flash("这件商品已经在你的收藏里了。", "info")
    elif product.seller_id == current_user.id:
        flash("不能收藏自己发布的商品。", "warning")
    else:
        db.session.add(Favorite(user_id=current_user.id, product_id=product.id))
        try:
            db.session.commit()
            flash("收藏成功。", "success")
        except IntegrityError:
            db.session.rollback()
            flash("这件商品已经在你的收藏里了。", "info")
    return redirect(url_for("marketplace.product_detail", product_id=product.id))


@marketplace_bp.post("/products/<int:product_id>/unfavorite")
@login_required
def remove_favorite(product_id):
    product = db.get_or_404(Product, product_id)
    favorite = Favorite.query.filter_by(user_id=current_user.id, product_id=product.id).first()
    if favorite:
        db.session.delete(favorite)
        db.session.commit()
        flash("已取消收藏。", "success")
    return redirect(url_for("marketplace.product_detail", product_id=product.id))


@marketplace_bp.post("/products/<int:product_id>/messages")
@login_required
def leave_message(product_id):
    product = db.get_or_404(Product, product_id)
    form = MessageForm()
    if not form.validate_on_submit():
        flash("留言不能为空，且不能超过 500 字。", "danger")
    elif product.seller_id == current_user.id:
        flash("卖家不能给自己的商品留言。", "warning")
    elif product.status != FOR_SALE or not product.is_public:
        flash("该商品当前不接受新留言。", "warning")
    else:
        db.session.add(Message(product_id=product.id, author_id=current_user.id, content=form.content.data.strip()))
        db.session.commit()
        flash("留言已发送。", "success")
    return redirect(url_for("marketplace.product_detail", product_id=product.id, _anchor="messages"))


@marketplace_bp.post("/messages/<int:message_id>/reply")
@login_required
def reply_message(message_id):
    parent = db.get_or_404(Message, message_id)
    product = parent.product
    form = MessageForm(prefix=f"reply-{parent.id}")
    if current_user.id != product.seller_id:
        abort(403)
    if parent.parent_id is not None:
        abort(400)
    if form.validate_on_submit():
        db.session.add(Message(product_id=product.id, author_id=current_user.id, parent_id=parent.id,
                               content=form.content.data.strip()))
        db.session.commit()
        flash("回复已发送。", "success")
    else:
        flash("回复不能为空，且不能超过 500 字。", "danger")
    return redirect(url_for("marketplace.product_detail", product_id=product.id, _anchor="messages"))
