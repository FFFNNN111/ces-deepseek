# CES DeepSeek GitHub 轻量版

这是只使用 DeepSeek 的 CES 评论分析网页。用户在页面里填写自己的 DeepSeek Key 后，可以测试连接并分析文本。

## 重要说明

- 默认 API 地址：`https://api.deepseek.com`
- 真实 DeepSeek Key 不写入代码。
- Key 只保存在当前浏览器的 `localStorage`。
- DeepSeek 连接失败时，页面会给出 `参考结果，不一定正确`，该结果不是模型分析。

## 本地运行

双击：

```text
启动项/启动CES网页版.bat
```

浏览器打开：

```text
http://127.0.0.1:8088
```

进入页面后填写自己的 DeepSeek Key，再点击“测试连接”或“开始分析”。

## 依赖安装

在本目录外已有虚拟环境时，可复用原项目虚拟环境。单独部署时安装：

```bash
pip install -r 后端代理/requirements-proxy.txt
```

启动后端：

```bash
python 后端代理/proxy.py
```

云平台启动命令示例：

```bash
gunicorn --chdir 后端代理 proxy:app --bind 0.0.0.0:$PORT --timeout 120
```

## 接口

- `GET /`：打开网页。
- `GET /api/health`：检查网页和后端代理是否可用。
- `POST /api/deepseek-test`：测试用户填写的 DeepSeek Key。
- `POST /api/deepseek-client`：代理请求 DeepSeek。

## 上传 GitHub 前检查

确认代码里没有真实 key：

```powershell
Get-ChildItem -Recurse -File | Select-String -Pattern "这里填写你自己的完整 key"
```

确认没有本地模型和训练数据：

```powershell
Test-Path .\机器学习模型
Test-Path .\训练数据
```
