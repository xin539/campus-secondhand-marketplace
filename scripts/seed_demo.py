from decimal import Decimal

from app import create_app, db
from app.models import Favorite, Message, Product, User

DEMO_PRODUCTS = [
    ("高等数学同济版第七版", "教材", "上学期使用，内页干净，少量铅笔笔记，适合继续复习。", "18.00"),
    ("降噪蓝牙耳机", "电子产品", "功能正常，配件齐全，已恢复出厂设置，可当面试听。", "89.00"),
    ("宿舍护眼台灯", "生活用品", "三档亮度，USB 供电，搬宿舍整理出来的。", "25.00"),
    ("概率论与数理统计", "教材", "课程结束转出，书角有轻微折痕，不影响阅读。", "15.00"),
    ("折叠瑜伽垫", "运动户外", "厚度适中，已清洁收纳，适合宿舍锻炼。", "32.00"),
    ("便携机械键盘", "电子产品", "87 键布局，连接稳定，附拔键器。", "128.00"),
    ("保温随行杯", "生活用品", "容量 450ml，杯盖密封正常，外观有轻微使用痕迹。", "20.00"),
    ("大学英语四级词汇书", "教材", "单词书配有索引，学习计划页未填写。", "12.00"),
    ("羽毛球拍一副", "运动户外", "两支入门球拍，拍线完好，附简易拍套。", "46.00"),
    ("桌面收纳架", "生活用品", "可拆装双层收纳架，搬离宿舍前转让。", "19.00"),
    ("Type-C 多功能转接器", "电子产品", "HDMI、USB 接口均可正常使用，适配常见笔记本。", "39.00"),
    ("中国近现代史纲要教材", "教材", "版本符合本学年课程使用，书面有少量划线。", "14.00"),
]


def get_demo_user(username, display_name):
    user = User.query.filter_by(username=username).first()
    if user is None:
        user = User(username=username, display_name=display_name)
        user.set_password("Campus123!")
        db.session.add(user)
    return user


def seed():
    db.create_all()
    seller = get_demo_user("seller_demo", "小林")
    buyer = get_demo_user("buyer_demo", "小周")
    db.session.flush()

    products = []
    for title, category, description, price in DEMO_PRODUCTS:
        product = Product.query.filter_by(seller_id=seller.id, title=title).order_by(Product.id).first()
        if product is None:
            product = Product(seller_id=seller.id, title=title, category=category,
                              description=description, price=Decimal(price))
            db.session.add(product)
        products.append(product)

    first_product = products[0]
    db.session.flush()
    if not Favorite.query.filter_by(user_id=buyer.id, product_id=first_product.id).first():
        db.session.add(Favorite(user_id=buyer.id, product_id=first_product.id))
    if not Message.query.filter_by(product_id=first_product.id, author_id=buyer.id).first():
        db.session.add(Message(product_id=first_product.id, author_id=buyer.id,
                               content="你好，请问可以在图书馆附近当面交易吗？"))
    db.session.commit()


if __name__ == "__main__":
    with create_app().app_context():
        seed()
    print("演示账号与商品数据已准备。")
