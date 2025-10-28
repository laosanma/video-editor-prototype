// API基础地址
const API_BASE_URL = 'http://localhost:5000/api';

// 全局状态
let currentProject = null;
let currentSceneIndex = 0;
let scenes = [];
let videoElement = null;

// 初始化
document.addEventListener('DOMContentLoaded', () => {
    initializeElements();
    bindEvents();
    checkConfig();
});

function initializeElements() {
    videoElement = document.getElementById('originalVideo');
}

function bindEvents() {
    // 上传视频
    document.getElementById('videoFile').addEventListener('change', handleVideoUpload);

    // 上传素材
    document.getElementById('materialFile').addEventListener('change', handleMaterialUpload);
    document.getElementById('uploadMaterialBtn').addEventListener('click', () => {
        document.getElementById('materialFile').click();
    });

    // 镜头切换
    document.getElementById('prevSceneBtn').addEventListener('click', () => changeScene(-1));
    document.getElementById('nextSceneBtn').addEventListener('click', () => changeScene(1));

    // 视频时间更新
    videoElement.addEventListener('timeupdate', handleVideoTimeUpdate);

    // 时间轴点击
    document.getElementById('timelineTrack').addEventListener('click', handleTimelineClick);

    // 配置按钮
    document.getElementById('configBtn').addEventListener('click', checkConfig);

    // 模态框关闭
    document.querySelector('.close').addEventListener('click', closeModal);
    document.getElementById('modal').addEventListener('click', (e) => {
        if (e.target.id === 'modal') closeModal();
    });

    // 重新上传按钮
    document.getElementById('uploadBtn').addEventListener('click', () => {
        document.getElementById('videoFile').click();
    });
}

// 检查配置
async function checkConfig() {
    try {
        const response = await fetch(`${API_BASE_URL}/config/check`);
        const data = await response.json();

        const message = `
            <h2>API配置状态</h2>
            <div style="margin: 20px 0;">
                <p style="margin: 10px 0;">
                    千问API: ${data.qianwen_configured ? '✅ 已配置' : '❌ 未配置'}
                </p>
                <p style="margin: 10px 0;">
                    阿里云ASR: ${data.asr_configured ? '✅ 已配置' : '❌ 未配置'}
                </p>
            </div>
            <p style="color: #888; font-size: 14px;">${data.message}</p>
            <p style="margin-top: 20px; color: #888; font-size: 12px;">
                配置文件位置: video-editor-prototype/config.json
            </p>
        `;

        showModal(message);
    } catch (error) {
        showModal(`<h2>配置检查失败</h2><p>${error.message}</p>`);
    }
}

// 处理视频上传
async function handleVideoUpload(event) {
    const file = event.target.files[0];
    if (!file) return;

    const uploadArea = document.getElementById('uploadArea');
    const progressContainer = document.getElementById('uploadProgress');
    const progressFill = document.getElementById('uploadProgressFill');
    const uploadStatus = document.getElementById('uploadStatus');

    // 显示进度条
    progressContainer.style.display = 'block';

    // 创建FormData
    const formData = new FormData();
    formData.append('video', file);

    try {
        // 上传视频
        uploadStatus.textContent = '上传中...';
        const uploadResponse = await fetch(`${API_BASE_URL}/upload`, {
            method: 'POST',
            body: formData
        });

        if (!uploadResponse.ok) throw new Error('上传失败');

        const uploadData = await uploadResponse.json();
        progressFill.style.width = '50%';

        // 处理视频
        uploadStatus.textContent = '处理中，请稍候...';
        showLoading('正在分析视频，这可能需要几分钟...');

        const processResponse = await fetch(`${API_BASE_URL}/process`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                filename: uploadData.filename
            })
        });

        if (!processResponse.ok) throw new Error('处理失败');

        const processData = await processResponse.json();
        progressFill.style.width = '100%';
        uploadStatus.textContent = '完成!';

        // 加载项目
        hideLoading();
        loadProject(processData.results);

        // 隐藏上传区域，显示工作区域
        uploadArea.style.display = 'none';
        document.getElementById('workArea').style.display = 'flex';

    } catch (error) {
        hideLoading();
        uploadStatus.textContent = '错误: ' + error.message;
        uploadStatus.style.color = '#dc3545';
        console.error('上传错误:', error);
    }
}

// 加载项目
function loadProject(data) {
    currentProject = data;
    scenes = data.scenes;
    currentSceneIndex = 0;

    // 设置视频源
    const videoFilename = data.video_path.split(/[/\\]/).pop();
    videoElement.src = `${API_BASE_URL}/video/${videoFilename}`;

    // 加载第一个镜头
    loadScene(0);
}

// 加载场景
function loadScene(index) {
    if (index < 0 || index >= scenes.length) return;

    currentSceneIndex = index;
    const scene = scenes[index];

    // 更新场景计数器
    document.getElementById('sceneCounter').textContent =
        `镜头 ${index + 1} / ${scenes.length}`;

    // 更新场景信息
    document.getElementById('sceneTime').textContent =
        `${formatTime(scene.start_time)} - ${formatTime(scene.end_time)}`;
    document.getElementById('sceneDuration').textContent =
        `${scene.duration.toFixed(1)}s`;

    // 设置视频时间到场景开始
    videoElement.currentTime = scene.start_time;

    // 加载台词
    loadDialogue(scene);

    // 加载脚本
    loadScript(scene);

    // 加载关键帧
    loadKeyframes(scene);

    // 加载素材
    loadMaterials(scene);

    // 更新时间轴
    updateTimeline(scene);
}

// 加载台词
function loadDialogue(scene) {
    const dialogueContent = document.getElementById('dialogueContent');

    if (scene.dialogue && scene.dialogue.trim()) {
        dialogueContent.innerHTML = `<p>${scene.dialogue}</p>`;
    } else {
        dialogueContent.innerHTML = `<p class="placeholder">该镜头没有台词</p>`;
    }
}

// 加载脚本
function loadScript(scene) {
    const scriptContent = document.getElementById('scriptContent');

    if (scene.script && scene.script.trim()) {
        // 将脚本内容格式化（简单的换行处理）
        const formattedScript = scene.script.replace(/\n/g, '<br>');
        scriptContent.innerHTML = `<p>${formattedScript}</p>`;
    } else {
        scriptContent.innerHTML = `<p class="placeholder">等待AI生成脚本...</p>`;
    }
}

// 加载关键帧
function loadKeyframes(scene) {
    const keyframesList = document.getElementById('keyframesList');
    keyframesList.innerHTML = '';

    if (!scene.keyframes || scene.keyframes.length === 0) {
        keyframesList.innerHTML = '<p class="placeholder">没有关键帧</p>';
        return;
    }

    scene.keyframes.forEach(keyframe => {
        const div = document.createElement('div');
        div.className = 'keyframe-item';

        const img = document.createElement('img');
        const imagePath = `/api/image/${currentProject.output_dir.split(/[/\\]/).pop()}/${scene.folder}/${keyframe.filename}`;
        img.src = `${API_BASE_URL.replace('/api', '')}${imagePath}`;
        img.alt = `关键帧 ${keyframe.keyframe_id}`;

        div.appendChild(img);
        div.addEventListener('click', () => {
            videoElement.currentTime = keyframe.time;
        });

        keyframesList.appendChild(div);
    });
}

// 加载素材
async function loadMaterials(scene) {
    const materialsList = document.getElementById('materialsList');
    const projectName = currentProject.output_dir.split(/[/\\]/).pop();

    try {
        const response = await fetch(
            `${API_BASE_URL}/materials/${projectName}/${scene.scene_id}`
        );
        const data = await response.json();

        if (!data.materials || data.materials.length === 0) {
            materialsList.innerHTML = `
                <div class="empty-state">
                    <p>还没有上传素材</p>
                    <p class="hint">点击上传素材按钮添加</p>
                </div>
            `;
            return;
        }

        materialsList.innerHTML = '';

        data.materials.forEach(material => {
            const div = document.createElement('div');
            div.className = 'material-item';

            const isVideo = material.filename.match(/\.(mp4|avi|mov|mkv)$/i);
            const element = document.createElement(isVideo ? 'video' : 'img');

            element.src = `${API_BASE_URL.replace('/api', '')}${material.url}`;
            element.alt = material.filename;

            const nameDiv = document.createElement('div');
            nameDiv.className = 'material-name';
            nameDiv.textContent = material.filename;

            div.appendChild(element);
            div.appendChild(nameDiv);

            div.addEventListener('click', () => {
                previewMaterial(material);
            });

            materialsList.appendChild(div);
        });

    } catch (error) {
        console.error('加载素材失败:', error);
        materialsList.innerHTML = '<p class="placeholder">加载素材失败</p>';
    }
}

// 预览素材
function previewMaterial(material) {
    const preview = document.getElementById('materialPreview');
    preview.innerHTML = '';

    const isVideo = material.filename.match(/\.(mp4|avi|mov|mkv)$/i);
    const element = document.createElement(isVideo ? 'video' : 'img');

    element.src = `${API_BASE_URL.replace('/api', '')}${material.url}`;
    element.alt = material.filename;

    if (isVideo) {
        element.controls = true;
    }

    preview.appendChild(element);
}

// 更新时间轴
function updateTimeline(scene) {
    const labels = document.getElementById('timelineLabels');
    labels.innerHTML = `
        <span>${formatTime(scene.start_time)}</span>
        <span>${formatTime(scene.end_time)}</span>
    `;
}

// 处理视频时间更新
function handleVideoTimeUpdate() {
    const scene = scenes[currentSceneIndex];
    if (!scene) return;

    const currentTime = videoElement.currentTime;

    // 更新时间指示器
    document.getElementById('dialogueTime').textContent = formatTime(currentTime);

    // 更新时间轴光标
    const progress = (currentTime - scene.start_time) / scene.duration;
    const cursor = document.getElementById('timelineCursor');
    cursor.style.left = `${Math.max(0, Math.min(100, progress * 100))}%`;

    // 如果播放超出当前镜头范围，自动切换到下一个镜头
    if (currentTime > scene.end_time && currentSceneIndex < scenes.length - 1) {
        changeScene(1);
    }
}

// 处理时间轴点击
function handleTimelineClick(event) {
    const scene = scenes[currentSceneIndex];
    if (!scene) return;

    const rect = event.currentTarget.getBoundingClientRect();
    const x = event.clientX - rect.left;
    const percentage = x / rect.width;

    const newTime = scene.start_time + (scene.duration * percentage);
    videoElement.currentTime = newTime;
}

// 切换场景
function changeScene(delta) {
    const newIndex = currentSceneIndex + delta;
    if (newIndex >= 0 && newIndex < scenes.length) {
        loadScene(newIndex);
    }
}

// 处理素材上传
async function handleMaterialUpload(event) {
    const files = event.target.files;
    if (!files || files.length === 0) return;

    const scene = scenes[currentSceneIndex];
    const projectName = currentProject.output_dir.split(/[/\\]/).pop();

    showLoading('上传素材中...');

    try {
        for (const file of files) {
            const formData = new FormData();
            formData.append('material', file);

            const response = await fetch(
                `${API_BASE_URL}/upload-material/${projectName}/${scene.scene_id}`,
                {
                    method: 'POST',
                    body: formData
                }
            );

            if (!response.ok) throw new Error('上传失败');
        }

        hideLoading();

        // 重新加载素材列表
        loadMaterials(scene);

        showModal('<h2>上传成功</h2><p>素材已保存到当前镜头文件夹</p>');

    } catch (error) {
        hideLoading();
        showModal(`<h2>上传失败</h2><p>${error.message}</p>`);
    }

    // 清空文件输入
    event.target.value = '';
}

// 工具函数：格式化时间
function formatTime(seconds) {
    const mins = Math.floor(seconds / 60);
    const secs = Math.floor(seconds % 60);
    return `${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
}

// 显示模态框
function showModal(content) {
    const modal = document.getElementById('modal');
    const modalBody = document.getElementById('modalBody');
    modalBody.innerHTML = content;
    modal.style.display = 'flex';
}

// 关闭模态框
function closeModal() {
    document.getElementById('modal').style.display = 'none';
}

// 显示加载遮罩
function showLoading(text = '处理中...') {
    const overlay = document.getElementById('loadingOverlay');
    const loadingText = document.getElementById('loadingText');
    loadingText.textContent = text;
    overlay.style.display = 'flex';
}

// 隐藏加载遮罩
function hideLoading() {
    document.getElementById('loadingOverlay').style.display = 'none';
}
