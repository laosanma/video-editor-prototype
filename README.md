# 视频编辑原型机

这是一个基于AI的视频编辑原型系统，使用千问大模型进行视频内容分析，并使用阿里云语音识别生成台词。

## 🎯 快速开始

> **💡 想先看看效果？**
>
> **Web桌面端版本**（推荐）⭐
> 📁 进入 `demo/` 文件夹，双击 `打开Web版.bat` 或直接打开 `demo-web.html`
>
> **移动端风格版本**
> 📁 进入 `demo/` 文件夹，双击 `打开演示.bat` 或直接打开 `demo.html`
>
> 无需安装、无需配置，立即查看原型机界面！
> 📖 查看 [演示版说明](demo/README_DEMO.md) | [版本对比](demo/版本说明.txt)

## 功能特性

- ✅ **自动镜头分割**: 使用PySceneDetect自动检测视频镜头切换点
- ✅ **关键帧提取**: 从每个镜头中自动提取关键帧
- ✅ **AI内容分析**: 使用千问大模型分析视频画面，生成脚本描述
- ✅ **语音识别**: 使用阿里云ASR识别视频中的语音，生成台词
- ✅ **三栏编辑界面**:
  - 左侧：原视频播放和关键帧预览
  - 中间：台词和脚本内容，支持时间同步
  - 右侧：素材上传和管理
- ✅ **时间同步**: 视频播放时，台词和脚本自动定位到对应时间点
- ✅ **素材管理**: 为每个镜头单独管理替换素材
- ✅ **文件夹组织**: 自动创建镜头文件夹，保存关键帧和素材

## 项目结构

```
video-editor-prototype/
├── backend/                 # 后端服务
│   ├── app.py              # Flask API服务
│   ├── config.py           # 配置管理
│   ├── video_processor.py  # 视频处理核心
│   ├── api_client.py       # API客户端（千问、阿里云ASR）
│   └── requirements.txt    # Python依赖
├── frontend/               # 前端界面
│   ├── index.html         # HTML页面
│   ├── style.css          # 样式文件
│   └── script.js          # JavaScript逻辑
├── uploads/               # 上传的视频文件
├── outputs/               # 处理后的输出文件
│   └── [项目名]/
│       ├── scene_001/     # 第1个镜头
│       │   ├── thumbnail.jpg
│       │   ├── keyframe_01.jpg
│       │   ├── analysis.json
│       │   ├── transcription.json
│       │   └── materials/  # 用户上传的素材
│       ├── scene_002/     # 第2个镜头
│       └── video_analysis.json
├── config.json.example    # 配置文件示例
└── README.md
```

## 安装步骤

### 1. 系统要求

- Python 3.8+
- FFmpeg (用于音频提取)
- Node.js (可选，如果需要前端开发)

### 2. 安装FFmpeg

**Windows:**
1. 从 [FFmpeg官网](https://ffmpeg.org/download.html) 下载
2. 解压到任意目录，例如 `C:\ffmpeg`
3. 将 `C:\ffmpeg\bin` 添加到系统环境变量PATH中

**macOS:**
```bash
brew install ffmpeg
```

**Linux:**
```bash
sudo apt-get install ffmpeg
```

### 3. 安装Python依赖

```bash
cd video-editor-prototype/backend
pip install -r requirements.txt
```

### 4. 配置API密钥

1. 复制配置文件：
```bash
cd video-editor-prototype
copy config.json.example config.json
```

2. 编辑 `config.json`，填入你的API密钥：

```json
{
  "qianwen_api": {
    "api_key": "你的千问API密钥",
    "endpoint": "https://dashscope.aliyuncs.com/api/v1/services/aigc/multimodal-generation/generation"
  },
  "ali_asr_api": {
    "app_key": "你的阿里云ASR APP KEY",
    "access_key_id": "你的阿里云Access Key ID",
    "access_key_secret": "你的阿里云Access Key Secret",
    "endpoint": "wss://nls-gateway-cn-shanghai.aliyuncs.com/ws/v1"
  },
  "server": {
    "host": "0.0.0.0",
    "port": 5000,
    "debug": true
  }
}
```

#### 获取API密钥

**千问API密钥:**
1. 访问 [阿里云DashScope](https://dashscope.aliyun.com/)
2. 注册/登录账号
3. 在控制台创建API Key
4. 复制API Key到配置文件

**阿里云ASR:**
1. 访问 [阿里云智能语音交互](https://www.aliyun.com/product/nls)
2. 开通服务
3. 在控制台获取 AppKey、Access Key ID 和 Access Key Secret

## 使用方法

### 1. 启动后端服务

```bash
cd video-editor-prototype/backend
python app.py
```

服务器将在 `http://localhost:5000` 启动。

### 2. 访问前端界面

在浏览器中打开前端页面：
- 方式1：直接打开 `video-editor-prototype/frontend/index.html`
- 方式2：访问 `http://localhost:5000` （需要配置静态文件服务）

### 3. 使用流程

1. **检查配置**: 点击右上角"配置检查"按钮，确认API密钥已正确配置
2. **上传视频**: 点击"上传视频"或选择文件上传
3. **等待处理**: 系统会自动进行镜头分割、关键帧提取、内容分析和语音识别
4. **查看结果**:
   - 左侧可以看到原视频和关键帧
   - 中间可以看到每个镜头的台词和脚本
   - 右侧可以上传替换素材
5. **镜头切换**: 使用顶部的"上一镜头"/"下一镜头"按钮切换
6. **上传素材**: 在右侧面板点击"上传素材"，选择要替换的视频或图片
7. **时间同步**: 播放视频时，中间的台词和脚本会自动定位到对应时间

## API接口文档

### 健康检查
```
GET /api/health
```

### 检查配置
```
GET /api/config/check
```

### 上传视频
```
POST /api/upload
Content-Type: multipart/form-data

Body:
  video: [视频文件]
```

### 处理视频
```
POST /api/process
Content-Type: application/json

Body:
  {
    "filename": "video.mp4"
  }
```

### 获取镜头列表
```
GET /api/scenes/{project_name}
```

### 获取单个镜头
```
GET /api/scene/{project_name}/{scene_id}
```

### 上传素材
```
POST /api/upload-material/{project_name}/{scene_id}
Content-Type: multipart/form-data

Body:
  material: [素材文件]
```

### 获取素材列表
```
GET /api/materials/{project_name}/{scene_id}
```

## 技术栈

### 后端
- **Flask**: Web框架
- **OpenCV**: 视频处理
- **PySceneDetect**: 镜头分割
- **FFmpeg**: 音频提取
- **阿里云DashScope**: 千问大模型API
- **阿里云NLS**: 语音识别API

### 前端
- **原生HTML/CSS/JavaScript**: 无框架，轻量级
- **Fetch API**: HTTP请求
- **Video.js**: 视频播放控制

## 注意事项

1. **API费用**: 千问API和阿里云ASR都是付费服务，请注意使用量
2. **视频大小**: 建议上传文件不超过500MB
3. **处理时间**: 视频处理时间取决于视频长度，通常需要几分钟
4. **浏览器兼容**: 推荐使用Chrome、Firefox或Edge浏览器
5. **CORS**: 如果前端和后端在不同域名，已配置CORS支持
6. **FFmpeg**: 确保FFmpeg已正确安装并在PATH中

## 常见问题

### Q: 上传视频后处理失败？
A: 检查以下几点：
- API密钥是否正确配置
- FFmpeg是否已安装
- 视频格式是否支持
- 查看后端控制台的错误信息

### Q: 语音识别结果为占位符？
A: 当前版本的语音识别是简化实现。要获得真实结果，需要完整实现阿里云ASR的WebSocket或REST API调用。

### Q: 千问API调用失败？
A:
- 确认API密钥是否有效
- 检查账户余额
- 查看API调用限制

### Q: 如何修改镜头检测灵敏度？
A: 在 `video_processor.py` 的 `detect_scenes()` 方法中修改 `threshold` 参数（默认27.0，范围0-100）

## 未来改进

- [ ] 支持更多视频格式
- [ ] 批量处理多个视频
- [ ] 导出编辑后的视频
- [ ] 实时预览编辑效果
- [ ] 支持更多AI模型
- [ ] 添加字幕生成功能
- [ ] 视频剪辑和合成功能

## 开发者

如需修改或扩展功能，请参考源代码注释。欢迎提交PR！

## 许可证

MIT License

---

**祝你使用愉快！**
