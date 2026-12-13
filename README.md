课程设计选题：题目二-校园二手交易平台

# 校园集市

一个用于课程设计的 Flask 校园二手交易平台。支持账号注册/登录、商品发布与多图上传、分类浏览、关键词搜索、分页、收藏、商品留言/卖家回复，以及个人中心管理。项目代码为本次从零组织的教学实现，AI 协助内容见 `docs/AI协作记录.md`；运行截图与测试数据属于演示数据。

## 功能清单

- 账号：注册、登录、退出；密码使用 Werkzeug 安全哈希保存。
- 商品：发布标题、描述、分类和价格；上传 1–3 张 JPG/PNG 图片；卖家查看自己的发布、更新在售/已售/下架状态或删除。
- 浏览：最新商品列表、八类分类筛选、标题/描述模糊搜索，首页展示最近 6 件，商品列表每页 12 件；页码只接受正整数，搜索值通过 ORM 参数绑定且 `%`、`_` 按字面量匹配。
- 收藏：收藏和取消收藏分开操作；应用层提示重复收藏，数据库联合唯一约束兜底防重。
- 留言：登录用户可向在售商品留言，发布者可回复；个人中心聚合自己商品收到的留言。
- 上传校验：仅 JPG/JPEG/PNG；逐个限制 2 MiB；检查图片真实解码格式；文件名使用随机 token，避免重名覆盖。请求总大小上限 7 MiB。
- 权限：登录保护发布、收藏、留言和管理；仅发布者可修改/删除商品或回复；登录重定向只接受站内路径。

## 技术结构

- Flask 应用工厂：`app/__init__.py`
- SQLAlchemy 数据模型位于 `app/models.py`。商城、认证和个人中心使用 `app/routes/` 下的蓝图，后台使用 `app/admin.py`。数据库维护命令位于 `app/commands.py`。
- Jinja 页面：`app/templates/`；样式：`app/static/css/site.css`
- 项目通过 PyMySQL 连接 MySQL 8.0+。Jinja 模板由 Flask 直接渲染，启动前无需构建前端。
- Flask-WTF 提供 CSRF token，Flask-Login 负责会话登录态。

## 环境与运行

推荐 Python 3.10 或更高版本。先进入本项目根目录，再执行：

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

先启动 MySQL 8.0+，并在项目根目录执行以下命令创建数据库：

```powershell
Get-Content -Raw -Encoding UTF8 database/schema.sql | mysql -u root -p
```

然后进入 MySQL 提示符，创建只供本项目使用的账号（把密码替换成自己的强密码）：

```sql
CREATE USER 'campus_app'@'127.0.0.1' IDENTIFIED BY '请替换为自己的强密码';
GRANT ALL PRIVILEGES ON campus_market.* TO 'campus_app'@'127.0.0.1';
FLUSH PRIVILEGES;
```

按“环境与运行”步骤安装依赖并复制 `.env.example` 为 `.env`，然后编辑连接配置，将 `replace-me` 换成刚设置的密码。数据库密码如果含 `@`、`/`、`#` 等保留字符，应先 URL 编码。初始化新库后即可启动。需要课程演示数据时，执行下方的 `seed-demo` 命令。

```powershell
flask --app run init-db
flask --app run seed-demo  # 可选
python run.py
```

浏览器打开 `http://127.0.0.1:5000/`。演示账号：`seller_demo` / `buyer_demo`，密码均为 `Campus123!`。演示账号不得用于公开部署；部署前要改密并设置随机 `SECRET_KEY`。

### MySQL 8.0 配置

1. 启动 MySQL，执行 `database/schema.sql` 创建 utf8mb4 数据库和 InnoDB 表。
2. 在 `.env` 中配置数据库连接（不要提交 `.env`）：

```text
SECRET_KEY=替换为足够随机的密钥
DATABASE_URL=mysql+pymysql://用户名:密码@127.0.0.1:3306/campus_market?charset=utf8mb4
```

3. `flask --app run init-db` 可补建缺失表。旧版数据库按下方后台说明运行 `upgrade-admin`。如需调整图片存储目录，可在 `.env` 设置 `UPLOAD_FOLDER`。留空时使用 `app/static/uploads/`。

## 运行检查

依赖安装后可用 `python -m pip check` 核对依赖，并用 `python -m flask --app run routes` 检查路由和应用加载。启动后打开首页、商品列表和详情页，登录后可检查个人中心与发布流程。重构范围和验收记录见 [重构记录](docs/REFACTORING.md)。

## 目录

```text
app/                    Flask 应用
  routes/               认证、商品和个人中心路由
  admin.py              管理后台路由
  commands.py           初始化、演示数据和旧库升级命令
  uploads.py            本地图片校验、写入和清理
  demo_catalog.py       演示商品图片映射
  models.py             数据模型
  forms.py              表单与校验规则
  templates/            Jinja 页面
  static/               CSS、图片和上传文件
database/schema.sql     MySQL 建表脚本（utf8mb4 / InnoDB）
docs/                   系统设计、AI 协作记录和项目日志
scripts/seed_demo.py    可重复执行的虚构演示数据脚本
requirements.txt        依赖列表
```

## 已知边界与提交前检查

- 图片保存在本地 `app/static/uploads/`，适合本地演示；多实例生产部署应替换为对象存储，并增加图片数量/单文件大小之外的总存储配额与清理策略。
- 新库采用 `db.create_all()` 初始化；已有库用 `upgrade-admin` 添加后台字段及日志表，命令可重复执行。尚未引入 Alembic，后续复杂变更应使用版本化迁移。
- 交易仅支持站内留言协调，没有在线支付、订单、身份认证或实时私信；这些功能不在课题二基础必做范围内。
- 本机 MySQL 8.0.42 的 `campus_market` 共 10 张表，其中 6 张对应当前应用，其他 4 张为旧库保留表。学校或公开部署环境需按实际配置复测。
- 上传前请检查理解代码、替换密钥、核对验收记录和个人信息。项目日志只记录本次实际完成的工作；后续工作应按实际日期续记。

## 公开参考资料

本实现仅对照课程题目要求，并参考公开项目 README 的模块划分方式作为需求梳理材料；查阅了相关路由和模板，没有复制或移植其源代码：

- `zhang-xianfa/sake-secondhand-marketplace` 项目 README：<https://github.com/zhang-xianfa/sake-secondhand-marketplace>


## 后台管理（2026年10月25日补充）

后台地址：`http://127.0.0.1:5000/admin/`，使用独立管理员账号登录。普通注册不会获得管理权限。

已有数据库先执行：

```powershell
.\.venv\Scripts\python.exe -m flask --app run upgrade-admin
.\.venv\Scripts\python.exe -m flask --app run create-admin admin_name
```

创建命令会提示输入并确认密码。若曾将本地管理员凭据保存在 `instance/admin_access.txt`，请勿将该文件随作业上传。

- 商品管理：搜索、状态筛选、分页、屏蔽与解除屏蔽。屏蔽不删除商品，也不会被卖家自行切换状态解除。
- 用户管理：搜索账号或昵称，停用与恢复普通用户。停用后既有登录在下次请求时失效，其商品暂不公开展示；管理员账号不允许在此停用。
- 留言管理：查询、删除留言及其回复。
- 操作记录：记录执行管理员、动作、对象及 UTC 时间，与修改操作在同一事务中提交。

新增 `users.is_admin/is_suspended`、`products.admin_hidden` 以及 `admin_logs`。当前共 6 张表。上传目录仍是静态文件目录，屏蔽控制商品页面展示，不负责撤回已知的图片直链。

2026 年 10 月的后台调整和验收结果见 [项目与调试记录](docs/PROJECT_LOG.md)。

## GitHub 参考比较

查阅日期：2026年10月25日。没有运行第三方项目，也没有导入其源码；以下结论来自 README、目录和所列代码文件。

| 项目 | 查阅内容 | 本项目的取舍 |
|---|---|---|
| [SAKE](https://github.com/zhang-xianfa/sake-secondhand-marketplace) | README、`app/routes/admin.py`、首页与后台模板 | 技术栈最接近，作为主要结构参考；保留 Flask 蓝图和服务端模板。其综合商城分类及大范围级联删除不适合本课设，未采用。 |
| [校园失物招领与二手交易平台](https://github.com/sdsgfh/campus-lost-and-found-platform) | README、后台路由登录部分、后台模板目录 | 参考用户管理、内容处理和操作记录的职责划分；不引入微信、Redis、OCR 和信誉积分。 |
| [campus-trade-flask2](https://github.com/jjj0624/campus-trade-flask2) | 根目录与 `app.py` | 使用单文件路由和直接 SQL，当前项目已有 ORM 和蓝图，替换不划算；保留现有组织方式。 |
| [SecondhandBook](https://github.com/RelaxedDong/SecondhandBook) | README | 主要是 Vue 构建说明，缺少本次需要的后台说明，不作为主要参考。 |

页面最终按校园信息栏目组织：文字分类、紧凑商品条目、清楚的价格和发布时间。学习场景照片使用项目已有本地资源，来源见 `app/static/images/PHOTO_SOURCES.md`。
