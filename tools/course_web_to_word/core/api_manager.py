# -*- coding: utf-8 -*-
"""
自动 API 识别和管理模块
支持 OpenAI 和火山引擎（字节豆包）的自动识别和调用
"""
import os
import json
from typing import Optional, Tuple, Dict, Any
from abc import ABC, abstractmethod
import requests


class APIProvider(ABC):
    """API 提供商基类"""
    
    @abstractmethod
    def call_api(self, prompt: str, model: str = None) -> str:
        """调用 API 并返回响应"""
        pass
    
    @abstractmethod
    def get_provider_name(self) -> str:
        """获取提供商名称"""
        pass


class OpenAIProvider(APIProvider):
    """OpenAI API 提供商"""
    
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.model = "gpt-3.5-turbo"
        self.api_endpoint = "https://api.openai.com/v1/chat/completions"
    
    def get_provider_name(self) -> str:
        return "OpenAI"
    
    def call_api(self, prompt: str, model: str = None) -> str:
        """调用 OpenAI API"""
        try:
            import openai
            openai.api_key = self.api_key
            
            response = openai.ChatCompletion.create(
                model=model or self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "你是一位专业的课程设计师和教育专家。"
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.3,
                max_tokens=4000,
                top_p=0.9
            )
            
            return response.choices[0].message.content
        
        except Exception as e:
            raise Exception(f"OpenAI API 调用失败: {e}")


class VolcanoEngineProvider(APIProvider):
    """火山引擎（字节豆包）API 提供商"""
    
    def __init__(self, api_key: str, secret_key: str = None, access_token: str = None):
        """
        初始化火山引擎提供商
        
        Args:
            api_key: API Key（访问密钥）
            secret_key: Secret Key（秘密密钥，可选）
            access_token: Access Token（可选，用于OAuth）
        """
        self.api_key = api_key
        self.secret_key = secret_key
        self.access_token = access_token
        # 火山引擎的 API 端点
        self.api_endpoint = "https://ark.cn-beijing.volces.com/api/v3/chat/completions"
        self.model = "doubao-lite-4k"  # 默认使用豆包轻版
    
    def get_provider_name(self) -> str:
        return "火山引擎"
    
    def call_api(self, prompt: str, model: str = None) -> str:
        """调用火山引擎 API"""
        try:
            headers = {
                "Authorization": f"Bearer {self.access_token or self.api_key}",
                "Content-Type": "application/json"
            }
            
            payload = {
                "model": model or self.model,
                "messages": [
                    {
                        "role": "system",
                        "content": "你是一位专业的课程设计师和教育专家。"
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                "temperature": 0.3,
                "max_tokens": 4000,
                "top_p": 0.9
            }
            
            response = requests.post(
                self.api_endpoint,
                json=payload,
                headers=headers,
                timeout=30
            )
            response.raise_for_status()
            
            result = response.json()
            if "choices" in result and len(result["choices"]) > 0:
                return result["choices"][0]["message"]["content"]
            else:
                raise Exception(f"API 返回格式错误: {result}")
        
        except Exception as e:
            raise Exception(f"火山引擎 API 调用失败: {e}")


class APIAutoDetector:
    """自动 API 类型检测器"""
    
    @staticmethod
    def detect_api_type(api_key: str) -> Tuple[str, Dict[str, str]]:
        """
        自动检测 API 类型
        
        Args:
            api_key: API 密钥
        
        Returns:
            (api_type, credentials) 元组
            api_type: "openai" 或 "volcano"
            credentials: 包含相关凭证的字典
        """
        
        # OpenAI 密钥识别：以 sk- 开头
        if api_key.startswith("sk-"):
            return "openai", {"api_key": api_key}
        
        # 火山引擎识别：通常较长且不以 sk- 开头
        # 可能包含多个密钥
        if len(api_key) > 20:
            # 可能是火山引擎的密钥
            # 尝试从环境变量或配置文件中查找 secret_key
            secret_key = os.getenv("VOLCANO_SECRET_KEY")
            access_token = os.getenv("VOLCANO_ACCESS_TOKEN")
            
            return "volcano", {
                "api_key": api_key,
                "secret_key": secret_key,
                "access_token": access_token or api_key  # 如果没有 token，使用 api_key
            }
        
        # 默认尝试 OpenAI
        return "openai", {"api_key": api_key}
    
    @staticmethod
    def test_connection(api_type: str, credentials: Dict[str, str]) -> bool:
        """
        测试 API 连接是否有效
        
        Args:
            api_type: API 类型 ("openai" 或 "volcano")
            credentials: 凭证字典
        
        Returns:
            连接是否成功
        """
        try:
            if api_type == "openai":
                provider = OpenAIProvider(credentials.get("api_key"))
                # 发送一个简单的测试请求
                response = provider.call_api("说'API 连接成功'")
                return "成功" in response or "success" in response.lower()
            
            elif api_type == "volcano":
                provider = VolcanoEngineProvider(
                    credentials.get("api_key"),
                    credentials.get("secret_key"),
                    credentials.get("access_token")
                )
                response = provider.call_api("说'API 连接成功'")
                return "成功" in response or "success" in response.lower()
            
            return False
        
        except Exception as e:
            print(f"连接测试失败: {e}")
            return False


class UnifiedAPIClient:
    """统一 API 客户端 - 自动选择合适的提供商"""
    
    def __init__(self, api_key: str, secret_key: str = None, access_token: str = None):
        """
        初始化统一 API 客户端
        
        Args:
            api_key: API 密钥
            secret_key: 秘密密钥（火山引擎）
            access_token: 访问令牌（火山引擎）
        """
        self.api_key = api_key
        self.secret_key = secret_key or os.getenv("VOLCANO_SECRET_KEY")
        self.access_token = access_token or os.getenv("VOLCANO_ACCESS_TOKEN")
        
        # 自动检测 API 类型
        self.api_type, self.credentials = APIAutoDetector.detect_api_type(api_key)
        
        # 创建对应的提供商实例
        if self.api_type == "openai":
            self.provider = OpenAIProvider(api_key)
            print(f"✓ 已检测到 OpenAI API")
        
        elif self.api_type == "volcano":
            self.provider = VolcanoEngineProvider(
                api_key,
                self.secret_key,
                self.access_token
            )
            print(f"✓ 已检测到火山引擎 API")
        
        else:
            raise ValueError(f"无法识别 API 类型: {api_key[:20]}...")
    
    def call(self, prompt: str, model: str = None) -> str:
        """
        调用 API（自动选择提供商）
        
        Args:
            prompt: 提示词
            model: 模型名称（可选）
        
        Returns:
            API 响应
        """
        return self.provider.call_api(prompt, model)
    
    def get_provider_name(self) -> str:
        """获取当前使用的提供商名称"""
        return self.provider.get_provider_name()
    
    def test_connection(self) -> bool:
        """测试 API 连接"""
        return APIAutoDetector.test_connection(self.api_type, self.credentials)


def test_api_auto_detection():
    """测试 API 自动检测功能"""
    
    print("=" * 70)
    print("🔍 API 自动识别测试")
    print("=" * 70)
    
    test_keys = [
        ("sk-test123456789abcdefg", "OpenAI 格式"),
        ("64a8c8f2b3c4d5e6f7g8h9i0j1k2l3m4n5o6p7q8r9s0t1u2v3w4x5y6z7", "火山引擎格式"),
    ]
    
    for key, description in test_keys:
        print(f"\n测试: {description}")
        print(f"密钥: {key[:30]}...")
        
        api_type, credentials = APIAutoDetector.detect_api_type(key)
        print(f"识别结果: {api_type}")
        print(f"凭证信息: {list(credentials.keys())}")


if __name__ == "__main__":
    # 运行自动检测测试
    test_api_auto_detection()
    
    print("\n" + "=" * 70)
    print("使用示例:")
    print("=" * 70)
    print("""
    # 自动检测并使用 API
    from api_manager import UnifiedAPIClient
    
    # 方式 1: 直接使用 OpenAI 密钥
    client = UnifiedAPIClient("sk-your-openai-key")
    response = client.call("你好，请介绍一下你自己")
    print(response)
    
    # 方式 2: 使用火山引擎密钥
    client = UnifiedAPIClient("your-volcano-key", secret_key="your-secret-key")
    response = client.call("你好，请介绍一下你自己")
    print(response)
    
    # 方式 3: 从环境变量自动加载
    import os
    api_key = os.getenv("API_KEY")
    client = UnifiedAPIClient(api_key)
    response = client.call("你好，请介绍一下你自己")
    print(response)
    """)
