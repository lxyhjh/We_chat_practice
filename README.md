# 闯关学习 MVP

基于 Taro + React/TypeScript 微信小程序前端和 FastAPI 后端的学习闯关 MVP。用户粘贴学习资料后，后端通过 OpenAI-compatible Chat Completions 接口生成 5 道四选一题；小程序逐题反馈并展示得分和错题解析。

本轮只支持粘贴文本，不包含文件/PDF、链接、账号、历史记录、数据库或真实分享。星币、计划卡片和分享卡仅为静态视觉。学习资料会发送到已配置的模型服务商，不会保存到本地数据库；请勿提交密钥或上传敏感资料。

## 环境要求

- Python 3.12+
- Node.js 18+
- npm
- uv（未安装时可运行 `python -m pip install uv`）
- 微信开发者工具；正式体验需使用自己的小程序 AppID

## 启动后端

在仓库根目录复制 `.env.example` 为 `.env`，填写模型服务商配置：

```dotenv
AI_BASE_URL=https://your-provider.example/v1
AI_API_KEY=your-secret-key
AI_MODEL=your-model-name
AI_TIMEOUT_SECONDS=30
```

`.env` 已被 Git 忽略。密钥只保存在后端，不能放进小程序配置或提交到仓库。未配置服务商时，生成接口会明确返回 `503`，不会用假题目伪装成功。

```powershell
python -m uv sync --group dev
python -m uv run uvicorn chuangguan_fuxian.api:app --host 127.0.0.1 --port 8000 --reload
```

开发设备需要通过局域网访问时，将 `127.0.0.1` 改为 `0.0.0.0`；API 文档位于 `http://127.0.0.1:8000/docs`，健康检查为 `GET /health`。

## 启动小程序

在 `mini-program/.env.example` 的基础上创建 `mini-program/.env.development`，配置后端地址：

```dotenv
TARO_APP_API_BASE_URL=http://127.0.0.1:8000
```

开发者工具连接同一台电脑时可使用上述地址；真机调试需改为电脑局域网 IP。微信开发者工具本地调试可按需关闭“校验合法域名”，正式发布必须使用已配置的 HTTPS 合法域名。小程序 API 地址不是密钥；`.env.development` 已被 Git 忽略。

```powershell
npm.cmd ci --prefix mini-program
npm.cmd run dev:weapp --prefix mini-program
```

在微信开发者工具中打开 `mini-program` 目录。`project.config.json` 使用 `touristappid` 占位；需要真机或发布时替换为自己的 AppID。

## 测试与构建

```powershell
python -m uv run pytest -q
npm.cmd run typecheck --prefix mini-program
npm.cmd run build:weapp --prefix mini-program
```

后端测试使用模拟服务商，不需要真实 API Key，覆盖请求边界、题目结构、模型输出校验、超时、上游错误和缺少配置等分支。前端构建产物写入 `mini-program/dist`，可删除后重新构建，不需要提交。

## API 契约

- `POST /api/quiz/generate`：请求体为 `{"content":"..."}`；资料长度为 10–12000 个字符。
- 成功响应包含恰好 5 道题；每题有题干、A–D 四个选项、正确选项 ID 和解析。
- 输入不合规返回 `422`；服务未配置返回 `503`；超时返回 `504`；服务商或输出校验失败返回 `502`。
- 判分在小程序中根据已返回的正确选项确定，不由模型临时裁判；本次状态仅保存在当前页面会话。

## 参考文档

- [Taro 官方文档](https://docs.taro.zone/)
- [FastAPI 官方测试文档](https://fastapi.tiangolo.com/tutorial/testing/)
- [OpenAI Python SDK](https://github.com/openai/openai-python)
