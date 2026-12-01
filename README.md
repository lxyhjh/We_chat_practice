# 闯关复习

基于 Taro 4、React、TypeScript 微信小程序前端与 FastAPI 后端的 MVP。核心流程为：输入学习内容、生成题目、逐题作答、查看 AI 学习分析报告。

## 项目结构

- `frontend/`：Taro 小程序，包含首页、答题页和学习报告页。
- `backend/`：FastAPI 服务、AI 题目与报告生成、评分逻辑和测试。
- `docs/`：需求相关方案与 UI 原型资料。
- `openspec/changes/core-learning-loop/`：核心学习闭环规格和任务拆解。

## 本地配置

在仓库根目录复制 `.env.example` 为 `.env`，只在本地填写服务密钥。`.env` 已被 Git 忽略，禁止将密钥放入前端代码或提交到仓库。

## 启动后端

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[test]"
uvicorn app.main:app --reload
```

后端默认监听 `http://127.0.0.1:8000`，健康检查和 API 文档分别位于 `/api/v1/health` 与 `/docs`。

用户系统为可选能力。配置 `.env.example` 中的 `DATABASE_URL`、`WECHAT_APP_ID`、`WECHAT_APP_SECRET`、`JWT_SECRET` 和 `COMPLETION_TICKET_SECRET` 后，在 `backend/` 目录运行 `python -m alembic upgrade head` 初始化 MySQL schema。未配置数据库或微信登录时，游客仍可使用现有闯关流程；用户登录/保存接口会明确返回服务未配置状态。

## 启动小程序

```powershell
cd frontend
npm.cmd ci
npm.cmd run dev:weapp
```

使用微信开发者工具打开 `frontend/`。开发 API 地址配置于 `frontend/config/dev.ts`；真机调试需将地址改为开发电脑的局域网 IP，正式发布则需要配置 HTTPS 合法域名。

## 测试与构建

```powershell
cd backend
python -m pytest
```

```powershell
cd frontend
npm.cmd run build:weapp
```
