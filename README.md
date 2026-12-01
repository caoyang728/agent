# AtomLite

一句话描述需求 → 智能体两段式生成（Spec → Build）→ 单文件网页在沙箱里直接跑起来 → 每次成功生成都是一个可回滚的版本。

Vue 3 + FastAPI + PostgreSQL，一条 `docker compose up` 起全栈。

---

## 快速开始

```bash
cp .env.example .env      # Windows: copy .env.example .env
docker compose up -d --build
```

打开 **http://localhost/**（nginx 监听 80）。

- 浏览器入口：`http://localhost/`，所有 `/api/*` 由 nginx 反代到 backend，同源、无 CORS 问题、SSE 不被缓冲。
- 想换端口：改 `.env` 的 `WEB_PORT`（例如 `8080`）后 `docker compose up -d`。
- API 直连端口 `8000` 也对外开放：`http://localhost:8000/api/health`、Swagger 文档 `http://localhost:8000/docs`。

三个容器：`db`(postgres:16) → `backend`(uvicorn) → `frontend`(nginx，反代 `/api` 且关闭 SSE 缓冲)。
停掉：`docker compose down`；连数据一起清空重来：`docker compose down -v`。

## 模型配置

`.env` 会被 compose 注入后端：

| 变量 | 说明 |
| --- | --- |
| `LLM_BASE_URL` | OpenAI 兼容地址。DeepSeek 用 `https://api.deepseek.com`（带不带 `/v1` 都可用） |
| `LLM_API_KEY` | 留空则自动进入模板演示模式 |
| `LLM_MODEL` | 模型名，如 `deepseek-flash` / `deepseek-chat` |
| `LLM_MAX_TOKENS` | 单次输出预算。**推理型模型（deepseek-flash）的思考过程也吃这个预算**，实测需开到 `32768` 才能稳定写出完整页面 |
| `LLM_TIMEOUT_SECONDS` | 单次模型调用超时，默认 300 |
| `MOCK_LLM` | `1` = 内置模板生成（离线、秒级、可演示换主题）；`0` = 真实调用 |

两种模式走同一套管线、SSE 事件、版本模型，所以演示随时可以互换。

实测（`deepseek-flash`）：首版 60–85s，产物 16–32KB；同一需求改成 `deepseek-chat` 会明显更快（非推理模型，不产生 `reasoning_content`）。

## 目录

```
backend/app
├── main.py            FastAPI 入口、建表、重启后回收僵死任务、示例数据
├── observability.py   request_id 中间件（纯 ASGI）+ 单行 JSON 日志
├── models.py          projects / messages / generations / generation_steps / versions
├── routers/           projects · messages · generations(SSE) · versions · share · events
├── services/
│   ├── pipeline.py    两段式生成编排、步骤推送、取消、并发限流、增量合并
│   ├── events.py      进程内事件总线：自增 seq + 按 Last-Event-ID 补发
│   ├── analytics.py   埋点最小集（单行 JSON，可 grep 出漏斗）
│   ├── versions.py    版本序号加锁自增、回滚、指令摘要
│   ├── prompts.py     Spec / Build / 修复提示词
│   └── seed.py        两个内置示例项目（不消耗模型额度）
└── llm/               OpenAI 兼容客户端（超时、429、截断识别）+ mock 模板

frontend/src
├── views/             HomeView（首页/项目列表）· WorkspaceView（对话+预览+版本）· ShareView（只读分享）
├── components/        chat（步骤卡/消息操作）· preview（沙箱 iframe）· versions（版本条）· CodeDrawer
├── stores/            session（匿名身份/项目列表）· workspace（SSE 状态机）
└── api/               fetch 封装 + 错误码到人话的映射
```

## 几个关键设计

1. **生成与请求解耦**：`POST /messages` 只落库并起后台协程，前端再订阅 `GET /generations/{id}/stream`。刷新、掉线、重连都不中断生成，重连时按 `Last-Event-ID` 增量补发。
2. **SSE 不持有 DB 会话**：每个事件独立短会话，长连接期间不占用连接池。
3. **`version` 事件只带元信息**：前端按 id 回拉 `code_html`，避免几百 KB 走事件流。
4. **版本是唯一真相**：预览永远渲染某个版本的 HTML；回滚 = 新建版本（`is_rollback_of` 指向源版本），历史一条不删。
5. **同项目串行**：PostgreSQL 部分唯一索引 `WHERE status IN ('running','canceling')` 兜底，重复提交直接 409 `GEN_BUSY`。
6. **沙箱**：iframe `sandbox="allow-scripts allow-forms allow-modals"`，**不加** `allow-same-origin`，生成物碰不到主站存储。
7. **输出加固**：剥代码围栏、只取 `<!DOCTYPE ... </html>`、校验非空/含 `<html`/≤512KB，不合格自动重试一次；`finish_reason=length` 且未闭合则报 `OUTPUT_TRUNCATED`。
8. **可观测**：每个请求注入 `X-Request-ID` 并写进 contextvar，后台生成任务由 `create_task` 继承同一 id，一次生成的访问日志、埋点日志串成一条线；埋点不建表，直接打单行 JSON，`docker logs | grep '"type": "event"'` 就能看漏斗。

## 3 分钟演示路径

1. **看现成结果**：首页「示例项目」→《手冲咖啡订阅落地页》。右侧预览真实可点（切方案、填表单），底部有 V1/V2，点 V1 预览回到初版，点「代码」看完整 HTML。
2. **从零生成**：返回首页，输入「做一个团队任务看板，支持拖拽任务卡片」→ 开始生成。左侧步骤卡依次点亮（理解需求 → 生成规格 → 编写代码 → 产出预览），「代码」抽屉里的内容实时增长，完成后预览出现可拖拽的看板。
3. **增量修改**：在对话框输入「把主色改成蓝色」→ 生成 V2，预览与代码都变了，V1 仍在。
4. **一键回滚**：底部选中 V1 → 「回滚到此版本」→ 时间轴追加 V3「回滚至 V1」，对话里插入一条系统说明当前基线。历史版本一个不少。
5. **对比与分叉**：选中某个版本 → 「版本对比」看行级 diff（默认最早 vs 最新）；「Remix」从该版本分叉出一个独立项目。
6. **带走成果**：「分享链接」→ 复制到无痕窗口打开，只有预览没有输入框；「导出 HTML」→ 双击本地可跑。
7. **兜底演示**：生成中点「停止」→ 消息标记已中断、无悬挂请求；生成中继续发送 → 进队列（显示「排队 N」，可取消），当前任务结束后自动执行。

## 测试

后端（标准库 `unittest`，无需额外依赖，43 个用例）：

```bash
docker compose exec backend python -m unittest discover -s tests -t . -v
```

覆盖：产物清洗（剥代码围栏 / 截取正文）、产物校验（空 / 缺 html / 超 512KB）、产物自检、事件总线（自增 seq、`version` 不覆盖 seq 的回归、增量补发、取消标记）、mock 意图识别与模板渲染、模型 JSON 解析兜底、可观测性（`request_id` 生成 / 复用上游 / 请求后重置 / 后台任务继承、埋点单行 JSON 与 `None` 字段剔除）。

看日志（访问日志与埋点都是单行 JSON）：

```bash
docker compose logs -f backend                      # 全部
docker compose logs backend | grep '"type": "event"' # 只看埋点
```

前端类型检查：

```bash
docker run --rm -v "$PWD/frontend:/app" -w /app node:20-alpine sh -c "npm ci && npx vue-tsc --noEmit"
```

## 接口

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| POST | `/api/projects` | 创建项目并启动首次生成 |
| GET | `/api/projects` | 按匿名身份列出项目 |
| GET | `/api/projects/{id}` | 项目详情（消息 + 版本 + 当前版本） |
| PATCH/DELETE | `/api/projects/{id}` | 重命名 / 删除 |
| POST | `/api/projects/{id}/fork` | 复制为我的项目（示例项目只读时用） |
| POST | `/api/projects/{id}/messages` | 发送指令，创建 generation |
| GET | `/api/generations/{id}/stream` | SSE：`step` / `delta` / `version` / `error` / `done` / `queue` / `notice` |
| POST | `/api/generations/{id}/cancel` | 中断生成 |
| GET | `/api/projects/{id}/versions` | 版本列表（不含 HTML） |
| GET | `/api/versions/{id}` | 版本详情（含 HTML） |
| POST | `/api/versions/{id}/rollback` | 回滚为新版本 |
| POST | `/api/versions/{id}/share` | 生成只读分享链接 |
| GET | `/api/share/{token}` | 只读版本内容（无需身份） |
| GET | `/api/examples` | 内置示例项目 |
| POST | `/api/events` | 前端埋点上报（当前仅 `export_clicked`） |
| GET | `/api/health` | 健康检查（含当前模型） |

错误响应用统一错误码（`GEN_BUSY` / `GEN_QUOTA` / `MODEL_TIMEOUT` / `OUTPUT_TRUNCATED` / `VERSION_LIMIT` …），前端映射成人话并给下一步动作。所有响应都带 `X-Request-ID`，可与后端日志一一对应。

## 已知取舍

- 建表用 SQLAlchemy `create_all` 自动同步；改表结构需要 `docker compose down -v` 重建数据库。
- 事件总线是进程内内存实现，**单实例**部署（多实例需要换 Redis Pub/Sub）。
- 匿名身份存 `localStorage`，换浏览器看不到旧项目；不做注册登录。
- 生成物限定单文件 HTML，不做多文件工程与依赖安装。
- 版本数上限 50、单版本 512KB，超限给提示不自动删除。
- 生成队列是**前端内存队列**：生成中可继续发送、可取消、当前任务结束后自动依次执行；刷新页面会丢失队列，暂不支持编辑与拖拽排序。
- 匿名项目 30 天未访问的自动清理**没有实现**，当前库只增不减；真要上线时加一个定时任务即可。
- 埋点走日志而非数据库，适合演示与排查，不适合直接做留存/漏斗分析（无索引、无聚合）。
- CI（lint + typecheck + build）未接，命令已在「测试」一节给出，可直接搬到流水线。
