# 校园集市重构与验收记录

2026 年 12 月 11 日

## 1. 原始架构

这是 Python 课程设计项目。浏览器通过 HTTP 表单使用 Flask 页面，Jinja2 在服务端渲染 HTML。CSS 和登录页的少量 JavaScript 直接由浏览器加载。Flask-Login 管理会话，Flask-WTF 提供表单和 CSRF 防护，Pillow 校验本地上传的 JPG 和 PNG。Flask-SQLAlchemy 通过 PyMySQL 访问 MySQL，`database/schema.sql` 和 ORM 模型都可用于建表。

| 路径 | 原始职责 |
|---|---|
| `run.py`、`config.py`、`app/__init__.py` | 本地启动、读取环境配置、创建应用和注册扩展 |
| `app/routes/{auth,marketplace,account}.py` | 注册登录、商品与收藏留言、个人中心 |
| `app/admin.py` | 后台页面、管理操作、旧库升级与创建管理员 |
| `app/{models,forms,uploads,demo_catalog}.py` | ORM、表单、图片校验、演示和旧库示意图映射 |
| `app/templates/`、`app/static/` | 服务端页面、样式、内置图片和本地上传 |
| `database/schema.sql`、`scripts/seed_demo.py` | 建表和演示数据入口 |
| `tests/test_marketplace.py` | unittest 用例，使用临时 SQLite |
| `README.md`、`docs/`、根目录 Word 文件 | 运行说明、设计、图片来源、历史资料和课程报告 |

原入口为 `python run.py`，依赖使用 `pip install -r requirements.txt` 安装，命令行由 `flask --app run` 加载应用。项目没有独立构建流程、前端包管理器、容器部署定义或第三方 HTTP API。运行期外部服务是 MySQL，演示图片与其他静态资源都由本地提供。

## 2. 重构后架构

Flask 工厂继续注册认证、商城、个人中心和后台四个蓝图。新增 `app/commands.py` 集中注册 `init-db`、`seed-demo`、`upgrade-admin` 与 `create-admin`。数据、页面模板与静态资源沿用原有目录和入口。

商品可见性同时用于 ORM 过滤和单件商品的权限判断。搜索转义、示意图优先级和图片清理各有一处实现。上传目录统一由应用配置解析，同一图片 URL 可以读取默认目录或自定义目录。已上传图片优先于示意图。首页在售数量遵循公开可见条件，个人中心收藏数量与实际可见条目一致。原有图片直链的访问规则沿用静态资源行为。

## 3. 审计分类

| 分类 | 结论 |
|---|---|
| A · KEEP | 保留所有业务页面与路由、四个 CLI 命令、表单和权限保护、后台操作记录、六张当前业务表的定义、演示数据和有效文档。 |
| B · REFACTOR | 分离后台路由与维护命令，整理上传生命周期、搜索筛选、列表查询和个人中心加载策略。 |
| C · MERGE | 合并商城和后台的字面量搜索、商品可见性判断、留言与回复字段、各页面的示意图匹配及个人中心缩略图。 |
| D · DELETE | 删除完整测试目录、项目源码旁的 Python 字节码缓存、未引用的表单提交字段、不可达分支、隐藏的重复排序文案、旧样式和冗余统计。 |
| E · REVIEW | 现有 MySQL 的 `categories`、`product_favorites` 等历史表涉及迁移和留档。已有 6 条商品匹配旧版图片，保留旧图和映射。`.work/style-revision` 是已有样式及报告备份，随用户资料保留。 |

引用检查包含蓝图和 CLI 的动态注册、Jinja 模板中的端点和数据字段、配置项、样式与图片路径、SQL 表关系及旧库迁移引用。

## 4. 删除、合并和修改清单

- 删除 `tests/test_marketplace.py`，以及根目录、`app/`、`app/routes/`、`scripts/` 和 `tests/` 下共 16 个项目字节码缓存。空的缓存目录和测试目录一并移除。
- 测试文件内包含 unittest 用例、临时 SQLite、图片夹具和测试专用 CSRF 覆盖。移除 README 中已失效的运行命令与 `.gitignore` 中的 pytest 缓存条目。unittest 属于 Python 标准库，`requirements.txt` 没有测试专用包。未新增测试代码。
- `app/forms.py` 的回复表单合并进留言表单，回复仍使用原字段名前缀。`app/admin.py` 和 `app/__init__.py` 的命令注册集中到新增的 `app/commands.py`。`app/templates/dashboard.html` 中两份缩略图模板合并为一个宏。功能文件级删除仅涉及测试文件。
- 已修改的 Python 文件为 `config.py`、`app/{__init__,admin,demo_catalog,forms,models,uploads}.py`、`app/routes/{account,auth,marketplace}.py` 和 `scripts/seed_demo.py`。
- 已修改的模板及样式为 `app/templates/{base,dashboard,detail,index}.html` 和 `app/static/css/site.css`。另更新 `README.md`、`.gitignore`、`docs/DESIGN.md` 与项目日志。
- 移除未读取的商城用户和已售统计、未渲染的 WTForms 提交字段、重复的示意图分支、可由现有默认值覆盖的配置和失效的 CSS。商品卡片的收藏图标、无障碍文字和价格符号恢复正常显示。
- 直接依赖移除数为 0。Flask、Flask-SQLAlchemy、Flask-Login、Flask-WTF、Pillow、PyMySQL 的 RSA 扩展和 python-dotenv 均有运行用途。现有虚拟环境中的额外工具属于本机安装，项目依赖清单未纳入这些工具。

## 5. 性能优化

查询商品、留言和后台列表时批量预取模板实际访问的关联数据。商城只查询当前页的收藏 ID，首页复用分页总数，后台用一条 SQL 返回概要计数，个人中心只查询当前标签的明细。演示数据命令复用已有应用上下文。

以下为同一本机 MySQL 库的单次请求 SQL 语句数。数字用于对比数据库往返次数。

| 场景 | 重构前 | 重构后 |
|---|---:|---:|
| 访客首页 | 6 | 3 |
| 访客商品列表 | 6 | 3 |
| 登录后商品列表 | 8 | 5 |
| 访客商品详情 | 4 | 3 |
| 个人中心「我发布的」 | 10 | 4 |
| 个人中心「我的收藏」 | 4 | 3 |

## 6. 功能验收

| 检查 | 结果 |
|---|---|
| 原有自动化用例 | 修改前与删除前各 20 项通过。原有的超量上传用例输出一条临时文件 `ResourceWarning`，用例通过。 |
| 依赖和静态检查 | 新建虚拟环境仅按 `requirements.txt` 安装即可加载路由，`pip check` 通过。在临时环境运行 Ruff 的 Pyflakes 规则，检查通过。 |
| Python、Jinja、路由和图片 | 15 个 Python 源文件编译成功，7 个 Jinja 模板加载成功，4 个 CLI 命令正常注册，18 张映射图片均存在。 |
| 实际本地启动 | `python run.py` 成功启动。首页、商品列表、商品详情、注册、登录、CSS 和分类图标均返回 HTTP 200。 |
| 本机 MySQL 连接 | 对 MySQL 8.0.42 的现有库完成只读核对和页面查询，读到 10 张表和 58 件商品。 |
| 隔离 MySQL 新库 | 导入建表脚本后得到 6 张业务表。`init-db`、连续两次 `seed-demo` 与 `create-admin` 执行成功，种子数据未重复。 |
| 隔离 MySQL 业务读写 | 注册、登录、退出、发布并读取自定义目录中的商品图、收藏、留言、卖家回复、商品状态改动和删除均通过。后台四个栏目正常渲染，屏蔽、恢复及审计写入成功。 |
| 旧库迁移 | 在隔离 MySQL 中连续运行两次 `upgrade-admin`，验证昵称、分类、商品状态和收藏迁移。旧收藏记录保留，新表只有一条对应记录。 |
| 公开部署、浏览器视觉和并发压测 | 未验证。实际现有数据库未执行写入或迁移命令。 |

## 7. 启动与恢复

项目根目录中已安装依赖并配置 `.env` 时，运行下列命令后访问 `http://127.0.0.1:5000/`。全新安装以及旧库升级见 [README](../README.md)。

```powershell
.\.venv\Scripts\python.exe run.py
```

工作目录及其父目录没有可用 Git 仓库，因此使用重构前的文件快照作为恢复点。`.work/refactor-baseline-20261211-201639/` 包含 ZIP、文件清单和 SHA-256。解压到独立目录即可比较原始文件。需要完全回退时，从 ZIP 恢复其中原始的已改和已删文件，并移除本次新增的 `app/commands.py` 与本记录。现有运行配置、凭据、数据库、上传文件、两个课程报告和样式历史备份均保留。
