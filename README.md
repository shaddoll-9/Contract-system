# 合同处理系统

基于大语言模型的销售合同信息提取系统，支持从PDF、Word文档中自动提取合同关键信息。

## 功能特性

- 📄 **多格式支持**: 支持 PDF、Word(.docx)、图片(.png/.jpg) 等多种文档格式
- 🤖 **智能识别**: 使用 LLM 判断文档是否为销售合同
- 🔍 **信息提取**: 自动提取合同名称、甲乙双方、合同金额、签订日期等关键信息
- 🔄 **工作流编排**: 使用 LangGraph 实现自动化工作流，支持重试机制
- ✅ **数据验证**: 对提取结果进行格式验证和完整性检查

## 技术栈

- **Python**: 3.11+
- **LangChain**: LLM 集成框架
- **LangGraph**: 工作流编排引擎
- **DeepSeek**: 大语言模型
- **RapidOCR**: OCR 文本识别
- **PyPDF2**: PDF 文本提取
- **python-docx**: Word 文档处理

## 项目结构

```
contract-system/
├── agent/                    # 智能体模块
│   ├── __init__.py
│   └── contract_agent.py     # 销售合同智能体（工作流定义）
├── ai/                       # AI 配置模块
│   ├── __init__.py
│   └── config.py             # 配置类（LLM、嵌入模型配置）
├── common/                   # 公共工具模块
│   ├── __init__.py
│   └── ocr.py                # OCR 工具类
├── test_doc/                 # 测试文档目录
│   └── 汽车销售买卖合同.pdf
├── .env                      # 环境变量配置
├── main.py                   # 主入口
├── pyproject.toml            # 项目依赖配置
└── README.md                 # 项目文档
```

## 快速开始

### 1. 安装依赖

```bash
pip install -e .
# 或使用 uv（推荐）
uv sync
```

### 2. 配置环境变量

编辑 `.env` 文件，配置 API Key：

```env
# DeepSeek Model
DEEPSEEK_MODEL="deepseek-chat"
DEEPSEEK_BASE_URL="https://api.deepseek.com/v1"
DEEPSEEK_API_KEY="your-api-key-here"

# BGE-M3 Embedding（可选）
BGE_M3_MODEL="bge-m3"
BGE_M3_BASE_URL="http://localhost:8082/"
BGE_M3_API_KEY="no_api_key"
```

### 3. 运行示例

```bash
python main.py
```

## 工作流说明

系统采用状态机工作流，包含以下节点：

1. **contract_file_orc**: 合同文件OCR处理，提取文本内容
2. **contract_str_judge**: 判断文本是否为销售合同
3. **extract_contract**: 从合同中提取关键信息
4. **extract_info_judge**: 验证提取信息的完整性和格式

### 提取字段

| 字段名 | 描述 | 格式要求 |
|--------|------|----------|
| contract_name | 合同名称 | 文本 |
| party_a | 甲方名称 | 文本 |
| party_b | 乙方名称 | 文本 |
| contract_amount | 合同金额 | ¥开头，如 ¥10000.00 |
| signing_date | 签订日期 | YYYY-MM-DD 格式 |

### 输出格式

```json
{
  "success": true,
  "error": "",
  "contract_info": {
    "contract_name": "汽车销售买卖合同",
    "party_a": "张三",
    "party_b": "李四",
    "contract_amount": "¥100000.00",
    "signing_date": "2024-01-15"
  }
}
```

## 重试机制

系统支持自动重试，每个节点最多重试 3 次：
- OCR 失败时自动重试
- 合同类型判断失败时自动重试
- 信息提取失败时自动重试

## 许可证

MIT License
