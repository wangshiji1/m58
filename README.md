# 文档智能处理系统

面向企业内部海量办公文档、技术资料的智能处理系统，结合大语言模型与文本处理技术，实现文档的自动化分类、关键词提取、全文检索和归档管理。

## 功能特性

### 核心功能
- **批量上传**：支持 Word (.doc/.docx)、PDF、纯文本 (.txt) 格式文件批量上传
- **智能分类**：自动识别文档类目（技术文档、产品文档、会议纪要等10大类）
- **关键词提取**：自动提取文档核心关键词，支持 TF-IDF 和 LLM 双模式
- **标签生成**：智能生成自定义标签，便于文档归类和检索
- **全文检索**：支持标题、内容、摘要的全文搜索
- **文档归档**：支持文档归档/取消归档，分类管理
- **数据统计**：可视化展示文档类目分布、热门关键词等统计信息

### 技术亮点
- **双模式智能处理**：配置 LLM API 密钥时使用大语言模型，无密钥时使用本地算法
- **开箱即用**：无需复杂配置，一键启动即可使用
- **现代化界面**：基于 React + Ant Design 的响应式管理界面
- **高性能后端**：基于 FastAPI 的异步处理框架

## 快速开始

### 环境要求
- Python 3.9+
- Node.js 16+
- Windows 10/11 或 Linux/MacOS

### 一键启动（Windows）

```bash
# 方式1：启动完整系统（推荐）
start_all.bat

# 方式2：仅启动后端
start_backend.bat

# 方式3：仅启动前端
start_frontend.bat
```

### 手动启动

#### 启动后端服务
```bash
cd backend
python -m venv venv
venv\Scripts\activate  # Windows
# source venv/bin/activate  # Linux/Mac
pip install -r requirements.txt
python main.py
```

#### 启动前端服务
```bash
cd frontend
npm install
npm run dev
```

### 访问地址
- 前端界面：http://localhost:3000
- 后端API：http://localhost:8000
- API文档：http://localhost:8000/docs

## 配置 LLM 智能处理（可选）

系统支持使用大语言模型提升智能处理效果。复制 `backend/.env.example` 为 `backend/.env` 并配置：

```env
LLM_API_URL=https://api.deepseek.com/v1/chat/completions
LLM_API_KEY=your_api_key
LLM_MODEL=deepseek-chat
```

支持的 LLM 服务商：
- DeepSeek
- OpenAI
- 通义千问
- 任何兼容 OpenAI API 格式的服务

**注意**：未配置 LLM 时，系统将使用本地 TF-IDF + jieba 算法进行处理，无需联网。

## 配置 OCR 扫描版PDF识别（可选）

系统支持对扫描版PDF（图片型PDF）进行OCR文字识别。

### Windows安装步骤

1. **安装Tesseract OCR引擎**
   ```bash
   # 使用scoop安装
   scoop install tesseract

   # 或使用choco安装
   choco install tesseract
   ```

2. **安装中文语言包**
   下载中文简体语言包 `chi_sim.traineddata`，放入Tesseract安装目录的 `tessdata` 文件夹。

3. **配置环境变量**
   确保Tesseract安装目录已添加到系统PATH环境变量。

4. **安装Python依赖**
   ```bash
   pip install pytesseract pdf2image Pillow
   ```

### 其他系统

- **Linux**: `sudo apt install tesseract-ocr tesseract-ocr-chi-sim`
- **Mac**: `brew install tesseract tesseract-lang`

**注意**：
- 未安装OCR工具时，系统仍可正常处理普通PDF和其他格式文件
- OCR识别会增加文件处理时间，大文件建议分批处理
- 扫描质量低的PDF可能识别效果有限

## 项目结构

```
m58/
├── backend/                    # 后端服务
│   ├── main.py                # FastAPI 主应用
│   ├── config.py              # 配置文件
│   ├── database.py            # 数据库连接
│   ├── models.py              # 数据模型
│   ├── schemas.py             # Pydantic 模式
│   ├── file_parser.py         # 文件解析模块
│   ├── llm_processor.py       # LLM 智能处理模块
│   ├── requirements.txt       # Python 依赖
│   └── uploads/               # 上传文件存储目录
├── frontend/                   # 前端应用
│   ├── src/
│   │   ├── pages/             # 页面组件
│   │   │   ├── Dashboard.tsx     # 数据概览
│   │   │   ├── DocumentList.tsx  # 文档列表
│   │   │   ├── DocumentSearch.tsx# 全文检索
│   │   │   ├── DocumentDetail.tsx# 文档详情
│   │   │   └── Archive.tsx       # 归档管理
│   │   ├── services/api.ts    # API 服务
│   │   ├── types/index.ts     # TypeScript 类型
│   │   ├── App.tsx            # 主应用
│   │   └── main.tsx           # 入口文件
│   ├── package.json
│   └── vite.config.ts
├── start_all.bat              # 一键启动脚本
├── start_backend.bat          # 后端启动脚本
├── start_frontend.bat         # 前端启动脚本
└── README.md                  # 项目说明
```

## API 接口

### 文档管理
- `POST /api/documents/upload` - 单文件上传
- `POST /api/documents/upload/batch` - 批量上传
- `GET /api/documents` - 获取文档列表
- `GET /api/documents/{id}` - 获取文档详情
- `GET /api/documents/{id}/content` - 获取文档内容
- `GET /api/documents/{id}/download` - 下载文档
- `PUT /api/documents/{id}` - 更新文档信息
- `DELETE /api/documents/{id}` - 删除文档

### 归档管理
- `PUT /api/documents/{id}/archive` - 归档文档
- `PUT /api/documents/{id}/unarchive` - 取消归档

### 搜索
- `POST /api/documents/search` - 全文检索

### 辅助接口
- `GET /api/categories` - 获取所有类目
- `GET /api/tags` - 获取所有标签
- `GET /api/keywords` - 获取热门关键词
- `GET /api/stats` - 获取统计信息

## 支持的文档格式

| 格式 | 扩展名 | 说明 |
|------|--------|------|
| Word 文档 | .docx | 完整支持（文本、表格） |
| Word 97-2003 | .doc | 需安装 antiword 工具 |
| PDF 文档 | .pdf | 完整支持 |
| 纯文本 | .txt | 支持 UTF-8、GBK、GB2312 等编码 |

## 类目体系

系统预置10大文档类目：
1. 技术文档
2. 产品文档
3. 会议纪要
4. 管理制度
5. 财务报表
6. 人事资料
7. 项目报告
8. 市场分析
9. 客户资料
10. 其他

## 常见问题

### Q: 上传文件后智能处理很慢？
A: 首次上传需要解析文件内容并进行智能处理，大文件可能需要较长时间。配置 LLM API 可提升处理质量，但会增加处理时间。

### Q: 如何重置数据库？
A: 删除 `backend/data/documents.db` 文件，系统会自动创建新的数据库。

### Q: 上传的文件存储在哪里？
A: 文件存储在 `backend/uploads/` 目录下，数据库中保存文件路径和元数据。

### Q: 支持哪些 LLM 模型？
A: 支持所有兼容 OpenAI Chat Completions API 格式的大语言模型。

## 技术栈

### 后端
- **框架**: FastAPI
- **数据库**: SQLite + SQLAlchemy
- **文件解析**: python-docx, pdfplumber
- **中文处理**: jieba
- **机器学习**: scikit-learn (TF-IDF)

### 前端
- **框架**: React 18 + TypeScript
- **UI组件**: Ant Design 5.x
- **构建工具**: Vite
- **路由**: React Router
- **HTTP客户端**: Axios

## 许可证

MIT License
