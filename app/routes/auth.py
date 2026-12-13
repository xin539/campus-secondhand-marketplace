from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user
from sqlalchemy.exc import IntegrityError

from app import db
from app.forms import LoginForm, RegisterForm
from app.models import User

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("marketplace.index"))
    form = RegisterForm()
    if form.validate_on_submit():
        username = form.username.data.strip()
        if User.query.filter_by(username=username).first():
            flash("该账号已被注册，请换一个账号。", "warning")
        else:
            user = User(username=username, display_name=form.display_name.data.strip())
            user.set_password(form.password.data)
            db.session.add(user)
            try:
                db.session.commit()
            except IntegrityError:
                db.session.rollback()
                flash("该账号已被注册，请换一个账号。", "warning")
            else:
                login_user(user)
                flash("注册成功，欢迎来到校园集市。", "success")
                return redirect(url_for("marketplace.index"))
    return render_template("auth.html", form=form, mode="register")


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("marketplace.index"))
    next_page = request.args.get("next", "")
    next_path = next_page.partition("?")[0]
    if request.method == "GET" and next_path == url_for("marketplace.new_product"):
        flash("发布商品需要先登录；登录成功后会继续进入发布页面。", "info")
    elif request.method == "GET" and next_path.startswith(url_for("account.dashboard")):
        flash("登录后即可进入个人中心，管理发布、收藏和留言。", "info")
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(username=form.username.data.strip()).first()
        if user and user.check_password(form.password.data):
            if not user.is_active:
                flash("该账号已停用，请联系管理员。", "warning")
                return render_template("auth.html", form=form, mode="login"), 403
            login_user(user)
            if (next_page.startswith("/") and not next_page.startswith("//") and "\\" not in next_page
                    and not any(ord(character) < 32 for character in next_page)):
                return redirect(next_page)
            return redirect(url_for("marketplace.index"))
        flash("账号或密码不正确。", "danger")
    return render_template("auth.html", form=form, mode="login")


@auth_bp.post("/logout")
@login_required
def logout():
    logout_user()
    flash("已安全退出。", "success")
    return redirect(url_for("marketplace.index"))
