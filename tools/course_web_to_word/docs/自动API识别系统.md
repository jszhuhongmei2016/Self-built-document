# 🔑 自动 API 识别系统使用指南

## 概述

课程转Word工具现已支持**自动识别** OpenAI 和火山引擎（字节豆包）的 API。你只需一次输入密钥，系统会自动识别是哪个平台，并调用对应的 API。

**不再需要手动切换或选择 API 类型！**

---

## 快速开始

### 方式一：自动识别（推荐）

```python
from unified import UnifiedAPIClient

# 直接用 API 密钥，自动识别类型
client = UnifiedAPIClient("sk-..." 或 "your-volcano-key...")
response = client.call("你好")
print(response)
```

### 方式二：直接在 GUI 中使用

1. 打开 GUI 应用
2. 在 **API 密钥** 字段输入你的密钥（支持 OpenAI 或火山引擎）
3. 如果使用火山引擎，可选在 **Secret Key** 字段输入秘密密钥
4. 点击 **💾 保存环境变量**
5. 选择输入方式，输入课程名称，开始转换！

系统会自动识别 API 类型并调用对应的服务。

---

## API 密钥识别规则

### OpenAI 密钥
- **特征**：以 `sk-` 开头
- **长度**：通常 48-50 个字符
- **格式示例**：`sk-proj-abc123def456...`
- **获取地址**：https://platform.openai.com/account/api-keys

### 火山引擎密钥
- **特征**：不以 `sk-` 开头，通常较长的字母数字组合
- **长度**：通常 20-50 个字符
- **需要信息**：
  - **API Key**：必需（访问密钥）
  - **Secret Key**：可选
  - **Access Token**：可选
- **获取地址**：https://console.volcengine.com/iam

### 自动识别逻辑

```
输入的密钥
  ↓
检查是否以 "sk-" 开头
  ↓
是 → OpenAI API ✓
否 → 火山引擎 API ✓
```

---

## 环境变量配置

### 环境变量名称

系统支持以下环境变量（按优先级）：

| 优先级 | 环境变量名 | 说明 |
|------|---------|------|
| 1 | `OPENAI_API_KEY` | OpenAI 官方 |
| 2 | `VOLCANO_API_KEY` | 火山引擎 API Key |
| 3 | `API_KEY` | 通用密钥 |

火山引擎的额外变量：
- `VOLCANO_SECRET_KEY`：秘密密钥
- `VOLCANO_ACCESS_TOKEN`：访问令牌

### 设置方式

#### 方式 1：PowerShell（临时，当前会话有效）
```powershell
# OpenAI
$env:OPENAI_API_KEY = "sk-your-key-here"

# 火山引擎
$env:VOLCANO_API_KEY = "your-volcano-key"
$env:VOLCANO_SECRET_KEY = "your-secret-key"
```

#### 方式 2：PowerShell（永久，全局有效）
```powershell
# OpenAI
[Environment]::SetEnvironmentVariable("OPENAI_API_KEY", "sk-your-key", [EnvironmentVariableTarget]::User)

# 火山引擎
[Environment]::SetEnvironmentVariable("VOLCANO_API_KEY", "your-key", [EnvironmentVariableTarget]::User)
```

#### 方式 3：.env 文件（本地项目）
在项目根目录创建 `.env` 文件：

```env
# OpenAI
OPENAI_API_KEY=sk-your-key-here

# 火山引擎
VOLCANO_API_KEY=your-volcano-key
VOLCANO_SECRET_KEY=your-secret-key
```

#### 方式 4：Windows 环境变量（全局）
1. 搜索 "环境变量" → 编辑系统环境变量
2. 点击 "环境变量" 按钮
3. 在 "用户变量" 或 "系统变量" 中，点击 "新建"
4. 变量名：`OPENAI_API_KEY` 或 `VOLCANO_API_KEY`
5. 变量值：你的密钥
6. 点击 "确定"，重启应用

---

## GUI 中的 API 密钥管理

### 🔑 API 密钥部分

```
┌─────────────────────────────────────────────────┐
│ 🔑 API 密钥（自动识别 OpenAI/火山引擎）      │
├─────────────────────────────────────────────────┤
│ API 密钥: [***...........................]  👁 💾 🔗 │
│ Secret Key: [***........................]  👁 💾    │
└─────────────────────────────────────────────────┘
```

### 按钮功能

| 按钮 | 功能 | 说明 |
|------|------|------|
| 👁 | 显示 | 显示密钥前 10 个字符（脱敏）|
| 💾 | 保存 | 保存到环境变量（当前进程） |
| 🔗 | 获取 | 打开 OpenAI 密钥管理页面 |

### 使用流程

```
1. 输入 API 密钥（或从环境变量自动加载）
    ↓
2. （可选）输入 Secret Key（仅火山引擎需要）
    ↓
3. 点击 💾 保存至环境变量
    ↓
4. 下次启动时自动加载
    ↓
5. 开始转换！
```

---

## 代码示例

### 例子 1：OpenAI（自动识别）

```python
from api_manager import UnifiedAPIClient
from ai_processor import process_webpage_to_course

# 自动识别为 OpenAI
client = UnifiedAPIClient("sk-proj-abc123...")
response = client.call("介绍一下 Python")
print(response)

# 或使用高级函数
course_text = process_webpage_to_course(
    "https://example.com/course",
    course_name="我的课程",
    api_key="sk-proj-abc123..."
)
```

### 例子 2：火山引擎（自动识别）

```python
from api_manager import UnifiedAPIClient
from ai_processor import process_webpage_to_course

# 自动识别为火山引擎
client = UnifiedAPIClient(
    api_key="your-volcano-key",
    secret_key="your-secret-key"
)
response = client.call("介绍一下 Python")
print(response)

# 或使用高级函数
course_text = process_webpage_to_course(
    "https://example.com/course",
    course_name="我的课程",
    api_key="your-volcano-key",
    secret_key="your-secret-key"
)
```

### 例子 3：从环境变量自动加载

```python
from api_manager import UnifiedAPIClient
import os

# 系统会按优先级从环境变量加载
# 如果设置了 OPENAI_API_KEY，使用 OpenAI
# 如果设置了 VOLCANO_API_KEY，使用火山引擎

api_key = os.getenv("OPENAI_API_KEY") or os.getenv("VOLCANO_API_KEY")
client = UnifiedAPIClient(api_key)
response = client.call("你好")
print(response)
```

---

## 故障排查

### 问题 1：密钥识别错误

**症状**：虽然输入了火山引擎密钥，但系统仍然尝试使用 OpenAI API

**原因**：系统根据密钥格式自动识别，可能出现误判

**解决**：
```python
from api_manager import APIAutoDetector

# 检查识别结果
api_type, credentials = APIAutoDetector.detect_api_type("your-key")
print(f"识别类型: {api_type}")  # 应该是 "openai" 或 "volcano"
```

### 问题 2：API 调用失败

**症状**：`API 调用失败: ...`

**原因**：
- 密钥无效或过期
- 网络连接问题
- 配额已用尽

**解决**：
1. 检查密钥是否正确
2. 测试网络连接
3. 检查 API 配额和费用

```python
from api_manager import APIAutoDetector

# 测试连接
api_type, creds = APIAutoDetector.detect_api_type("your-key")
is_working = APIAutoDetector.test_connection(api_type, creds)
if is_working:
    print("✓ 连接成功")
else:
    print("✗ 连接失败")
```

### 问题 3：Secret Key 无法保存

**症状**：点击保存按钮后没有反应

**原因**：Secret Key 为空或权限问题

**解决**：
- 确保输入了 Secret Key（可选但推荐）
- 检查是否有环境变量写入权限

---

## 最佳实践

### ✅ 推荐做法

1. **使用环境变量**
   ```powershell
   $env:OPENAI_API_KEY = "sk-..."
   python gui_app.py
   ```

2. **分离开发和生产密钥**
   - 开发环境：临时会话变量
   - 生产环境：系统级别环境变量

3. **定期轮换密钥**
   - OpenAI：定期在平台重新生成
   - 火山引擎：基于安全政策定期更新

4. **监控 API 使用**
   - OpenAI：https://platform.openai.com/account/billing/limits
   - 火山引擎：火山控制台-账单中心

### ❌ 避免做法

1. **将密钥硬编码到代码中**
   ```python
   # ❌ 不要这样做
   api_key = "sk-abc123..."
   ```

2. **在公开仓库中提交密钥**
   ```bash
   # 使用 .gitignore 忽略包含密钥的文件
   echo ".env" >> .gitignore
   ```

3. **在截图或日志中暴露密钥**
   - 系统包含脱敏机制，但仍需小心

4. **使用过期或无效的密钥**
   - 定期检查密钥状态

---

## 故障排查清单

- [ ] API 密钥格式正确（`sk-` 或火山引擎格式）
- [ ] 环境变量已正确设置
- [ ] 网络连接正常
- [ ] secret_key（火山引擎）是否需要
- [ ] API 配额是否充足
- [ ] 是否使用了过期的密钥
- [ ] 防火墙是否阻止了 API 请求

---

## 支持的 API 端点

### OpenAI
- 官网：https://openai.com/
- API 文档：https://platform.openai.com/docs
- 密钥管理：https://platform.openai.com/account/api-keys
- 模型：gpt-3.5-turbo（默认）、gpt-4 等

### 火山引擎
- 官网：https://www.volcengine.com/
- 控制台：https://console.volcengine.com/
- 模型：doubao-lite-4k（默认）、doubao-pro 等

---

## 更新日志

### v2.0.0（当前版本）
- ✨ 新增自动 API 识别功能
- ✨ 支持火山引擎 API
- 🔧 改进密钥管理界面
- 🐛 修复 OpenAI 1.0 兼容性问题

---

**需要帮助？**
- 查看 GUI 应用中的 ❓ 帮助按钮
- 查看项目 README.md
- 检查 API 官方文档
