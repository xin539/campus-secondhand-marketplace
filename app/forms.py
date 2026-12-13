from flask_wtf import FlaskForm
from wtforms import DecimalField, PasswordField, SelectField, StringField, TextAreaField
from wtforms.validators import DataRequired, EqualTo, Length, NumberRange, Regexp

from app.models import CATEGORIES


class RegisterForm(FlaskForm):
    username = StringField("登录账号", validators=[DataRequired(), Length(min=3, max=32), Regexp(r"^[A-Za-z0-9_]+$")])
    display_name = StringField("昵称", validators=[DataRequired(), Length(min=2, max=40)])
    password = PasswordField("密码", validators=[DataRequired(), Length(min=8, max=64)])
    confirm = PasswordField("确认密码", validators=[DataRequired(), EqualTo("password", message="两次输入的密码不一致。")])


class LoginForm(FlaskForm):
    username = StringField("登录账号", validators=[DataRequired(), Length(max=32)])
    password = PasswordField("密码", validators=[DataRequired()])


class ProductForm(FlaskForm):
    title = StringField("商品标题", validators=[DataRequired(), Length(min=2, max=100)])
    description = TextAreaField("商品描述", validators=[DataRequired(), Length(min=5, max=3000)])
    category = SelectField("商品分类", choices=[(name, name) for name in CATEGORIES], validators=[DataRequired()])
    price = DecimalField("价格（元）", places=2, validators=[DataRequired(), NumberRange(min=0.01, max=999999.99)])


class MessageForm(FlaskForm):
    content = TextAreaField("留言内容", validators=[DataRequired(), Length(min=1, max=500)])
