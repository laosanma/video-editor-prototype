import json
import os
from pathlib import Path

class Config:
    def __init__(self, config_path='config.json'):
        self.config_path = config_path
        self.config = self.load_config()

    def load_config(self):
        """加载配置文件"""
        # 尝试从项目根目录加载config.json
        root_config = Path(__file__).parent.parent / self.config_path

        if root_config.exists():
            with open(root_config, 'r', encoding='utf-8') as f:
                return json.load(f)
        else:
            # 如果config.json不存在，提示用户创建
            print(f"警告: 配置文件 {root_config} 不存在")
            print(f"请复制 config.json.example 为 config.json 并填入你的API密钥")
            return self.get_default_config()

    def get_default_config(self):
        """返回默认配置"""
        return {
            "qianwen_api": {
                "api_key": "",
                "endpoint": "https://dashscope.aliyuncs.com/api/v1/services/aigc/multimodal-generation/generation"
            },
            "ali_asr_api": {
                "app_key": "",
                "access_key_id": "",
                "access_key_secret": "",
                "endpoint": "wss://nls-gateway-cn-shanghai.aliyuncs.com/ws/v1"
            },
            "server": {
                "host": "0.0.0.0",
                "port": 5000,
                "debug": True
            }
        }

    def get(self, key, default=None):
        """获取配置项"""
        keys = key.split('.')
        value = self.config
        for k in keys:
            if isinstance(value, dict):
                value = value.get(k, default)
            else:
                return default
        return value

# 全局配置实例
config = Config()
