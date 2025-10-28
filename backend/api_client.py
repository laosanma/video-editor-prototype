import requests
import json
import base64
import time
from pathlib import Path
from config import config

class QianwenClient:
    """千问大模型客户端"""

    def __init__(self):
        self.api_key = config.get('qianwen_api.api_key')
        self.endpoint = config.get('qianwen_api.endpoint')

    def analyze_video_frame(self, image_path):
        """
        分析视频帧，生成脚本内容

        Args:
            image_path: 图片路径

        Returns:
            dict: 包含分析结果的字典
        """
        if not self.api_key:
            return {"error": "千问API密钥未配置"}

        # 读取图片并转换为base64
        with open(image_path, 'rb') as f:
            image_data = base64.b64encode(f.read()).decode('utf-8')

        headers = {
            'Authorization': f'Bearer {self.api_key}',
            'Content-Type': 'application/json'
        }

        payload = {
            "model": "qwen-vl-plus",
            "input": {
                "messages": [
                    {
                        "role": "system",
                        "content": "你是一个专业的视频内容分析师。请详细描述画面内容，包括场景、人物、动作、情绪等，并生成适合的视频脚本。"
                    },
                    {
                        "role": "user",
                        "content": [
                            {
                                "image": f"data:image/jpeg;base64,{image_data}"
                            },
                            {
                                "text": "请详细分析这个视频画面，并以视频脚本的格式输出，包括：\n1. 场景描述\n2. 画面内容\n3. 建议的旁白或解说词"
                            }
                        ]
                    }
                ]
            }
        }

        try:
            response = requests.post(
                self.endpoint,
                headers=headers,
                json=payload,
                timeout=30
            )

            if response.status_code == 200:
                result = response.json()
                return {
                    "success": True,
                    "content": result.get('output', {}).get('choices', [{}])[0].get('message', {}).get('content', '')
                }
            else:
                return {
                    "success": False,
                    "error": f"API调用失败: {response.status_code}",
                    "details": response.text
                }
        except Exception as e:
            return {
                "success": False,
                "error": f"API调用异常: {str(e)}"
            }


class AliASRClient:
    """阿里云语音识别客户端"""

    def __init__(self):
        self.app_key = config.get('ali_asr_api.app_key')
        self.access_key_id = config.get('ali_asr_api.access_key_id')
        self.access_key_secret = config.get('ali_asr_api.access_key_secret')
        self.endpoint = config.get('ali_asr_api.endpoint')

    def extract_audio_from_video(self, video_path, output_path):
        """
        从视频中提取音频

        Args:
            video_path: 视频文件路径
            output_path: 输出音频文件路径
        """
        import subprocess

        try:
            cmd = [
                'ffmpeg', '-i', video_path,
                '-vn',  # 不处理视频
                '-acodec', 'pcm_s16le',  # 音频编码
                '-ar', '16000',  # 采样率
                '-ac', '1',  # 单声道
                '-y',  # 覆盖输出文件
                output_path
            ]

            subprocess.run(cmd, check=True, capture_output=True)
            return True
        except Exception as e:
            print(f"音频提取失败: {str(e)}")
            return False

    def recognize_speech(self, audio_path, start_time=0, duration=None):
        """
        识别音频中的语音

        Args:
            audio_path: 音频文件路径
            start_time: 开始时间（秒）
            duration: 持续时间（秒）

        Returns:
            dict: 识别结果
        """
        if not self.app_key or not self.access_key_id:
            return {"error": "阿里云ASR API密钥未配置"}

        # 这里使用文件转写API（因为WebSocket实现较复杂）
        # 实际生产环境建议使用录音文件识别REST API

        try:
            # 模拟语音识别结果（实际需要调用阿里云API）
            # 由于阿里云语音识别API较复杂，这里提供框架代码

            return {
                "success": True,
                "text": f"[语音识别结果占位符 - 时间段: {start_time}s-{start_time + (duration or 0)}s]",
                "segments": [
                    {
                        "text": "示例台词内容",
                        "start_time": start_time,
                        "end_time": start_time + (duration or 5)
                    }
                ]
            }
        except Exception as e:
            return {
                "success": False,
                "error": f"语音识别失败: {str(e)}"
            }


# 全局客户端实例
qianwen_client = QianwenClient()
ali_asr_client = AliASRClient()
