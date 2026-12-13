"""商品图片校验与本地存储。"""
import io
import secrets
from pathlib import Path

from flask import current_app
from PIL import Image


def validate_uploads(files):
    selected = [item for item in files if item and item.filename]
    if not 1 <= len(selected) <= 3:
        return None, "请上传 1 至 3 张商品图片。"
    prepared = []
    max_bytes = current_app.config["MAX_IMAGE_BYTES"]
    extensions = current_app.config["ALLOWED_IMAGE_EXTENSIONS"]
    for item in selected:
        suffix = Path(item.filename).suffix[1:].lower()
        if suffix not in extensions:
            return None, "图片仅支持 JPG、JPEG 或 PNG 格式。"
        data = item.stream.read(max_bytes + 1)
        if not data:
            return None, "上传的图片不能为空。"
        if len(data) > max_bytes:
            return None, "单张图片不能超过 2 MB。"
        try:
            with Image.open(io.BytesIO(data)) as image:
                if image.format not in {"JPEG", "PNG"}:
                    return None, "图片内容必须为 JPG 或 PNG。"
                actual_format = image.format
                image.verify()
        except (Image.DecompressionBombError, OSError, ValueError):
            return None, "图片文件无法读取，请重新选择有效图片。"
        expected_format = "PNG" if suffix == "png" else "JPEG"
        if actual_format != expected_format:
            return None, "图片扩展名与实际格式不一致，请重新选择文件。"
        prepared.append((data, "png" if actual_format == "PNG" else "jpg"))
    return prepared, None


def write_upload(data, extension, saved_paths):
    filename = f"{secrets.token_hex(16)}.{extension}"
    output = Path(current_app.config["UPLOAD_FOLDER"]) / filename
    with output.open("xb") as stream:
        saved_paths.append(output)
        stream.write(data)
    return filename


def remove_uploads(filenames):
    root = Path(current_app.config["UPLOAD_FOLDER"])
    for filename in filenames:
        if Path(filename).name != filename or filename in {"", ".", ".."}:
            current_app.logger.warning("跳过无效的商品图片文件名")
            continue
        try:
            (root / filename).unlink(missing_ok=True)
        except OSError:
            current_app.logger.exception("无法清理商品图片")
