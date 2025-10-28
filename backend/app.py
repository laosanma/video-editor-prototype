from flask import Flask, request, jsonify, send_from_directory, send_file
from flask_cors import CORS
from werkzeug.utils import secure_filename
import os
import json
from pathlib import Path
import shutil

from config import config
from video_processor import VideoProcessor

app = Flask(__name__)
CORS(app)

# 配置
UPLOAD_FOLDER = Path(__file__).parent.parent / 'uploads'
OUTPUT_FOLDER = Path(__file__).parent.parent / 'outputs'
FRONTEND_FOLDER = Path(__file__).parent.parent / 'frontend'
ALLOWED_EXTENSIONS = {'mp4', 'avi', 'mov', 'mkv', 'flv'}
MATERIAL_EXTENSIONS = {'mp4', 'avi', 'mov', 'mkv', 'jpg', 'jpeg', 'png', 'gif'}

UPLOAD_FOLDER.mkdir(exist_ok=True)
OUTPUT_FOLDER.mkdir(exist_ok=True)

app.config['UPLOAD_FOLDER'] = str(UPLOAD_FOLDER)
app.config['OUTPUT_FOLDER'] = str(OUTPUT_FOLDER)
app.config['MAX_CONTENT_LENGTH'] = 500 * 1024 * 1024  # 500MB


def allowed_file(filename, extensions):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in extensions


@app.route('/api/health', methods=['GET'])
def health_check():
    """健康检查"""
    return jsonify({
        'status': 'ok',
        'message': 'Video Editor Prototype API is running'
    })


@app.route('/api/config/check', methods=['GET'])
def check_config():
    """检查API配置状态"""
    qianwen_configured = bool(config.get('qianwen_api.api_key'))
    asr_configured = bool(config.get('ali_asr_api.app_key'))

    return jsonify({
        'qianwen_configured': qianwen_configured,
        'asr_configured': asr_configured,
        'message': '请在config.json中配置API密钥' if not (qianwen_configured and asr_configured) else '配置完成'
    })


@app.route('/api/upload', methods=['POST'])
def upload_video():
    """上传视频文件"""
    if 'video' not in request.files:
        return jsonify({'error': '没有上传文件'}), 400

    file = request.files['video']

    if file.filename == '':
        return jsonify({'error': '文件名为空'}), 400

    if file and allowed_file(file.filename, ALLOWED_EXTENSIONS):
        filename = secure_filename(file.filename)
        filepath = UPLOAD_FOLDER / filename
        file.save(str(filepath))

        return jsonify({
            'success': True,
            'filename': filename,
            'filepath': str(filepath),
            'message': '视频上传成功'
        })
    else:
        return jsonify({'error': '不支持的文件格式'}), 400


@app.route('/api/process', methods=['POST'])
def process_video():
    """处理视频：镜头分割、关键帧提取、内容分析、语音识别"""
    data = request.json
    filename = data.get('filename')

    if not filename:
        return jsonify({'error': '未提供文件名'}), 400

    video_path = UPLOAD_FOLDER / filename

    if not video_path.exists():
        return jsonify({'error': '视频文件不存在'}), 404

    # 创建输出目录
    output_name = video_path.stem
    output_dir = OUTPUT_FOLDER / output_name

    # 如果目录已存在，清空它
    if output_dir.exists():
        shutil.rmtree(output_dir)
    output_dir.mkdir(parents=True)

    try:
        # 处理视频
        processor = VideoProcessor(str(video_path), str(output_dir))
        results = processor.process_video()

        return jsonify({
            'success': True,
            'results': results,
            'message': '视频处理完成'
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'处理失败: {str(e)}'
        }), 500


@app.route('/api/scenes/<project_name>', methods=['GET'])
def get_scenes(project_name):
    """获取项目的所有镜头信息"""
    project_dir = OUTPUT_FOLDER / project_name
    analysis_file = project_dir / 'video_analysis.json'

    if not analysis_file.exists():
        return jsonify({'error': '项目不存在'}), 404

    with open(analysis_file, 'r', encoding='utf-8') as f:
        data = json.load(f)

    return jsonify(data)


@app.route('/api/scene/<project_name>/<int:scene_id>', methods=['GET'])
def get_scene(project_name, scene_id):
    """获取特定镜头的详细信息"""
    scene_dir = OUTPUT_FOLDER / project_name / f"scene_{scene_id:03d}"

    if not scene_dir.exists():
        return jsonify({'error': '镜头不存在'}), 404

    # 读取分析结果
    analysis_file = scene_dir / 'analysis.json'
    transcription_file = scene_dir / 'transcription.json'

    scene_data = {}

    if analysis_file.exists():
        with open(analysis_file, 'r', encoding='utf-8') as f:
            scene_data['analysis'] = json.load(f)

    if transcription_file.exists():
        with open(transcription_file, 'r', encoding='utf-8') as f:
            scene_data['transcription'] = json.load(f)

    # 获取关键帧列表
    keyframes = []
    for kf in scene_dir.glob('keyframe_*.jpg'):
        keyframes.append({
            'filename': kf.name,
            'path': f'/api/image/{project_name}/scene_{scene_id:03d}/{kf.name}'
        })

    scene_data['keyframes'] = keyframes
    scene_data['thumbnail'] = f'/api/image/{project_name}/scene_{scene_id:03d}/thumbnail.jpg'

    return jsonify(scene_data)


@app.route('/api/upload-material/<project_name>/<int:scene_id>', methods=['POST'])
def upload_material(project_name, scene_id):
    """上传素材到指定镜头文件夹"""
    if 'material' not in request.files:
        return jsonify({'error': '没有上传文件'}), 400

    file = request.files['material']

    if file.filename == '':
        return jsonify({'error': '文件名为空'}), 400

    if file and allowed_file(file.filename, MATERIAL_EXTENSIONS):
        scene_dir = OUTPUT_FOLDER / project_name / f"scene_{scene_id:03d}"

        if not scene_dir.exists():
            return jsonify({'error': '镜头文件夹不存在'}), 404

        # 创建素材子文件夹
        materials_dir = scene_dir / 'materials'
        materials_dir.mkdir(exist_ok=True)

        filename = secure_filename(file.filename)
        filepath = materials_dir / filename
        file.save(str(filepath))

        return jsonify({
            'success': True,
            'filename': filename,
            'filepath': str(filepath),
            'url': f'/api/material/{project_name}/{scene_id}/{filename}',
            'message': '素材上传成功'
        })
    else:
        return jsonify({'error': '不支持的文件格式'}), 400


@app.route('/api/materials/<project_name>/<int:scene_id>', methods=['GET'])
def get_materials(project_name, scene_id):
    """获取指定镜头的所有素材"""
    materials_dir = OUTPUT_FOLDER / project_name / f"scene_{scene_id:03d}" / 'materials'

    if not materials_dir.exists():
        return jsonify({'materials': []})

    materials = []
    for file in materials_dir.iterdir():
        if file.is_file():
            materials.append({
                'filename': file.name,
                'url': f'/api/material/{project_name}/{scene_id}/{file.name}',
                'size': file.stat().st_size
            })

    return jsonify({'materials': materials})


@app.route('/api/image/<project_name>/<scene_folder>/<filename>', methods=['GET'])
def serve_image(project_name, scene_folder, filename):
    """提供图片文件"""
    image_dir = OUTPUT_FOLDER / project_name / scene_folder
    return send_from_directory(str(image_dir), filename)


@app.route('/api/material/<project_name>/<int:scene_id>/<filename>', methods=['GET'])
def serve_material(project_name, scene_id, filename):
    """提供素材文件"""
    materials_dir = OUTPUT_FOLDER / project_name / f"scene_{scene_id:03d}" / 'materials'
    return send_from_directory(str(materials_dir), filename)


@app.route('/api/video/<filename>', methods=['GET'])
def serve_video(filename):
    """提供原始视频文件"""
    return send_from_directory(str(UPLOAD_FOLDER), filename)


@app.route('/api/projects', methods=['GET'])
def list_projects():
    """列出所有项目"""
    projects = []

    for project_dir in OUTPUT_FOLDER.iterdir():
        if project_dir.is_dir():
            analysis_file = project_dir / 'video_analysis.json'
            if analysis_file.exists():
                with open(analysis_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    projects.append({
                        'name': project_dir.name,
                        'total_scenes': data.get('total_scenes', 0),
                        'video_path': data.get('video_path', '')
                    })

    return jsonify({'projects': projects})


@app.route('/', methods=['GET'])
def serve_index():
    """提供前端首页"""
    return send_from_directory(str(FRONTEND_FOLDER), 'index.html')


@app.route('/<path:filename>', methods=['GET'])
def serve_static(filename):
    """提供前端静态文件"""
    # 只服务前端文件（html, css, js）
    if filename.endswith(('.html', '.css', '.js', '.ico', '.png', '.jpg', '.svg')):
        return send_from_directory(str(FRONTEND_FOLDER), filename)
    else:
        return jsonify({'error': '文件不存在'}), 404


if __name__ == '__main__':
    host = config.get('server.host', '0.0.0.0')
    port = config.get('server.port', 5000)
    debug = config.get('server.debug', True)

    print("="*50)
    print("视频编辑原型机 API 服务器")
    print("="*50)
    print(f"服务器地址: http://{host}:{port}")
    print(f"前端页面: http://localhost:{port}")
    print("="*50)

    app.run(host=host, port=port, debug=debug)
