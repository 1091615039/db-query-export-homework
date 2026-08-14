# 智能数据库查询与导出工具

一个基于 FastAPI + React 的数据库查询工具，支持 PostgreSQL / MySQL 连接、元数据浏览、手写 SQL、自然语言生成 SQL，以及 CSV / JSON 数据导出。

本仓库是《AI 编程实战营》第一次作业的完整提交项目。新增功能的设计和测试说明见 [FEATURE_EXPORT.md](FEATURE_EXPORT.md)。

## 本次新增功能

- 查询完成后，界面主动询问是否导出当前结果。
- 当前查询结果可下载为 CSV 或 JSON，无需再次访问数据库。
- `RUN + CSV` / `RUN + JSON` 可在一次操作中完成“执行查询 + 下载文件”。
- 后端新增 `POST /api/v1/dbs/{name}/query/export` 自动化接口。
- 新增命令行入口，可通过一个简单命令执行查询并保存导出文件。
- CSV 使用 UTF-8 BOM，中文内容可直接被 Excel 正确识别。
- 对逗号、双引号、换行、NULL、日期、Decimal 和嵌套值进行了兼容处理。

## 效果截图

![数据查询与 CSV、JSON 导出界面](docs/images/export-feature-overview.png)

更聚焦结果表和下载按钮的截图见 [docs/images/export-results.png](docs/images/export-results.png)。两张图片均由本项目实际运行后生成，可直接用于作业提交。

## 项目结构

```text
.
├── backend/                      # FastAPI 后端（Python 3.12+）
│   ├── app/services/export.py    # CSV / JSON 序列化模块
│   └── scripts/query_and_export.py
├── frontend/                     # React + TypeScript 前端
│   └── src/services/export.ts    # 浏览器端导出模块
├── fixtures/                     # REST API 示例
└── FEATURE_EXPORT.md             # 作业要求的功能设计文档
```

## 启动项目

### 1. 后端

```powershell
cd backend
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
Copy-Item .env.example .env
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

如果只使用手写 SQL 与导出功能，`.env` 中可以先填写测试用的 `OPENAI_API_KEY`；只有自然语言生成 SQL 会真正调用该服务。

### 2. 前端

另开一个终端：

```powershell
cd frontend
npm install
npm run dev
```

浏览器打开 `http://localhost:5173`，添加一个 PostgreSQL 或 MySQL 数据库连接后即可查询和导出。

## 一条命令查询并导出

后端运行后，可以不打开浏览器，直接调用自动化脚本：

```powershell
cd backend
.\.venv\Scripts\python.exe scripts\query_and_export.py `
  --database demo `
  --sql "SELECT * FROM users LIMIT 100" `
  --format csv `
  --output exports\users.csv
```

将 `--format` 改为 `json` 即可生成 JSON。较长 SQL 可以使用 `--sql-file query.sql`。

## 测试

```powershell
# 后端导出专项测试
cd backend
$env:OPENAI_API_KEY="test-key"
.\.venv\Scripts\python.exe -m pytest tests\unit\test_export.py tests\unit\test_api_export.py -v

# 前端测试与生产构建
cd ..\frontend
npm test -- --run
npm run build
```

## 安全边界

所有查询仍经过原项目的 SQL 校验和行数限制，导出接口不会绕过只读限制；连接信息和 OpenAI Key 只保存在本地 `.env`，不会提交到 Git。
