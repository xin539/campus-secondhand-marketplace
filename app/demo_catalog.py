"""Sample images for seeded products and listings from the earlier demo database."""

CATALOG_PHOTO_MAP = {
    "高等数学同济版第七版": "item-book-statistics.jpg",
    "降噪蓝牙耳机": "item-headphones.jpg",
    "宿舍护眼台灯": "item-desk-lamp.jpg",
    "概率论与数理统计": "item-book-history.jpg",
    "折叠瑜伽垫": "item-yoga-mat.jpg",
    "便携机械键盘": "item-mechanical-keyboard.jpg",
    "保温随行杯": "item-travel-mug.jpg",
    "大学英语四级词汇书": "item-book-english.jpg",
    "羽毛球拍一副": "item-badminton-racket.jpg",
    "桌面收纳架": "item-desk-organizer.jpg",
    "Type-C 多功能转接器": "item-usbc-hub.jpg",
    "中国近现代史纲要教材": "item-book-textbooks.jpg",
}

LEGACY_PHOTO_MAP = {
    "免费赠送：数据线": "legacy-cable.jpg",
    "免费赠送：马克杯": "legacy-mug.jpg",
    "免费赠送：收纳篮": "legacy-basket.jpg",
    "免费赠送：小盆栽": "legacy-plant.jpg",
    "免费赠送：旧书文件夹": "legacy-folders.jpg",
    "免费赠送：衣架一组": "legacy-hangers.jpg",
}


def sample_photo(product):
    if product.images:
        return None
    if product.seller.username == "seller_demo" and product.title in CATALOG_PHOTO_MAP:
        return CATALOG_PHOTO_MAP[product.title]
    return LEGACY_PHOTO_MAP.get(product.title)
