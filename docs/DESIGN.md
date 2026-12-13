# 校园集市系统设计

## 1. 选题和目标

路线 B，题目二“校园二手交易平台”。系统围绕课程要求的发布、浏览、搜索、收藏和留言完成主要交易沟通流程。普通访客可以查看在售商品；登录用户可以发布、收藏或留言；发布者可回复留言，并在个人中心管理自己商品。

## 2. 系统结构

```mermaid
flowchart LR
  B[浏览器] -->|HTTP 表单 / 页面请求| F[Flask 路由与权限校验]
  F --> V[Jinja2 模板与静态样式]
  F --> O[SQLAlchemy ORM]
  O --> D[(MySQL 8+)]
  F --> U[本地图片目录]
  U --> B
```

请求经 Flask 路由校验表单、登录状态和资源归属后，由 ORM 访问数据库；模板负责展示服务端查询结果。上传图片单独存文件系统，关系表保存随机文件名与商品外键。

## 3. ER 图

```mermaid
erDiagram
  USERS ||--o{ ADMIN_LOGS : moderates
  USERS ||--o{ PRODUCTS : publishes
  PRODUCTS ||--o{ PRODUCT_IMAGES : contains
  USERS ||--o{ FAVORITES : saves
  PRODUCTS ||--o{ FAVORITES : saved_by
  USERS ||--o{ MESSAGES : writes
  PRODUCTS ||--o{ MESSAGES : receives
  MESSAGES o|--o{ MESSAGES : replies
  USERS {
    int id PK
    varchar username UK
    varchar display_name
    boolean is_admin
    boolean is_suspended
    varchar password_hash
    datetime created_at
  }
  PRODUCTS {
    int id PK
    int seller_id FK
    varchar title
    text description
    varchar category
    decimal price
    boolean admin_hidden
    varchar status
    datetime created_at
  }
  PRODUCT_IMAGES {
    int id PK
    int product_id FK
    varchar filename UK
    smallint position
  }
  FAVORITES {
    int id PK
    int user_id FK
    int product_id FK
    datetime created_at
  }
  ADMIN_LOGS {
    int id PK
    int admin_id FK
    varchar action
    varchar target
    datetime created_at
  }
  MESSAGES {
    int id PK
    int product_id FK
    int author_id FK
    int parent_id FK
    varchar content
    datetime created_at
  }
```

## 4. 表结构与约束

| 表 | 核心字段 | 约束/用途 |
|---|---|---|
| `users` | `id`, `username`, `display_name`, `password_hash`, `created_at` | 用户名唯一；密码只保存哈希值 |
| `products` | `seller_id`, `title`, `description`, `category`, `price`, `status`, `created_at` | 商品属于一个卖家；价格 DECIMAL；状态限定为在售/已售/下架 |
| `product_images` | `product_id`, `filename`, `position` | 每件商品最多三张由发布校验保证；文件名唯一且随机生成 |
| `favorites` | `user_id`, `product_id`, `created_at` | `(user_id, product_id)` 联合唯一，防止重复收藏 |
| `messages` | `product_id`, `author_id`, `parent_id`, `content`, `created_at` | 一级留言的 `parent_id` 为空；卖家回复通过自关联指向一级留言 |

外键使用 InnoDB，删商品/用户时级联清理关联行。商品图片是文件系统资产，删除商品时路由额外清除图片文件。

## 5. 核心业务流程

### 发布商品

登录 → 填写标题/描述/分类/价格 → 服务端校验字段与图片数量、扩展名、文件字节数和真实图像格式 → 随机生成文件名并保存图片 → 写入 `products` 与 `product_images` → 跳转详情。

### 搜索和分页

首页接收 `q/category/page` → 页码仅接受正整数 → 分类必须来自服务端固定选项 → 将搜索内容作为 ORM 参数绑定，并转义 `%` 与 `_` → 按发布时间倒序查询，首页展示 6 件，全部商品页每页 12 件。

### 收藏与留言

登录后对商品单独执行收藏或取消收藏；应用层重复检查并由唯一约束兜底。留言仅允许其他登录用户对在售商品提交；只有商品发布者能回复，`parent_id` 关联原留言。

### 个人中心

按当前登录用户和活动标签加载商品、可见收藏或一级留言的明细，其他标签仅查询数量。更新状态/删除/回复前再验证资源所有者，不能信任表单传入的用户 ID。

## 6. 主要路由

| 方法 | 路径 | 说明 |
|---|---|---|
| GET/POST | `/register`, `/login` | 注册、登录 |
| POST | `/logout` | 退出 |
| GET | `/`, `/products` | 首页与商品列表，支持分类、关键词、价格筛选和排序 |
| GET/POST | `/products/new` | 发布商品和图片 |
| GET | `/products/<id>` | 商品详情与留言 |
| POST | `/products/<id>/favorite` | 收藏（重复请求显示提示） |
| POST | `/products/<id>/unfavorite` | 取消收藏 |
| POST | `/products/<id>/messages` | 买家留言 |
| POST | `/messages/<id>/reply` | 商品卖家回复一级留言 |
| GET | `/account`, `/account/<tab>` | 个人中心，标签为 `listings`、`favorites` 或 `messages` |
| POST | `/account/products/<id>/status` | 商品发布者更新状态 |
| POST | `/account/products/<id>/delete` | 商品发布者删除商品 |

## 7. 工程权衡与待改进

先选同步表单提交和服务端模板，减少课程项目依赖；图片保存在本地，方便演示但不适合横向扩展。当前未实现交易订单、站内私信和图片压缩；管理员可手动屏蔽商品、停用账号和删除留言。扩大使用范围时应补数据库迁移、对象存储、速率限制、CSRF之外的安全审计与更完整的并发测试。


## 8. 管理员与平台处理

`app/admin.py` 使用独立蓝图。初始化、演示数据、旧库升级与创建管理员的 CLI 命令集中在 `app/commands.py`。所有后台页面与写操作都先检查登录，再检查 `is_admin`，未登录跳转登录，普通用户返回 403。写操作使用 POST 和 CSRF 校验。

| 字段或表 | 作用 |
|---|---|
| users.is_admin | 管理员角色，只通过本机 CLI 创建 |
| users.is_suspended | 停用标记，影响登录、现有会话加载及商品公开展示 |
| products.admin_hidden | 平台屏蔽标记，与卖家商品状态分别保存 |
| admin_logs | 管理员、动作、对象和 UTC 时间；不保存密码或留言原文 |

后台 `/admin/`、`/admin/users`、`/admin/messages`、`/admin/logs` 分别显示商品、用户、留言、操作记录。列表支持关键词和每页15条分页。停用用户不会删除其历史数据；解除屏蔽也不会改动卖家原先设置的商品状态。管理员账号受到保护，不能在用户管理页停用。

用户可自行删除商品及其图片；管理员对商品使用可恢复的屏蔽。静态图片链接没有额外鉴权，已知图片地址在商品被屏蔽后仍可访问，这是当前本地存储方案的限制。
