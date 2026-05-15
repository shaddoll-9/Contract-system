"""配置文件"""

# pylint: disable = invalid-name

import os
from enum import Enum
from pydantic import SecretStr
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()


class EmbeddingModel(Enum):
    """Embedding 模型枚举"""

    QWEN3 = "qwen3"
    BGE_M3 = "bge_m3"


class Config:
    """配置类"""

    def __init__(self):
        # 模型选择 - 直接在代码中设置
        self.embedding_model_choice = EmbeddingModel.BGE_M3  # 默认使用 BGE-M3 模型
        # 可根据需要切换：EmbeddingModel.QWEN3 或 EmbeddingModel.BGE_M3

        # LLM API配置
        self.LLM: str | None = os.getenv("DEEPSEEK_MODEL")
        self.LLM_BASE_URL: str | None = os.getenv("DEEPSEEK_BASE_URL")
        api_key = os.getenv("DEEPSEEK_API_KEY")
        self.LLM_API_KEY: SecretStr | None = SecretStr(api_key) if api_key else None

        # Embedding 模型配置
        if self.embedding_model_choice == EmbeddingModel.QWEN3:
            self.EMBEDDING_MODEL: str | None = os.getenv("QWEN3_EMBEDDING_0.6B_MODEL")
            self.EMBEDDING_BASE_URL: str | None = os.getenv("QWEN3_EMBEDDING_0.6B_BASE_URL")
            api_key = os.getenv("QWEN3_EMBEDDING_0.6B_API_KEY")
        elif self.embedding_model_choice == EmbeddingModel.BGE_M3:
            self.EMBEDDING_MODEL: str | None = os.getenv("BGE_M3_MODEL")
            self.EMBEDDING_BASE_URL: str | None = os.getenv("BGE_M3_BASE_URL")
            api_key = os.getenv("BGE_M3_API_KEY")
        else:
            raise ValueError(f"不支持的 Embedding 模型: {self.embedding_model_choice}")
        self.EMBEDDING_API_KEY: SecretStr | None = SecretStr(api_key) if api_key else None

        # 模型参数
        self.TEMPERATURE: float = 0.7
        self.TOP_P: float = 0.95


# 创建配置实例
config = Config()
