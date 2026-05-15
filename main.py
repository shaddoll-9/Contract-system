"""合同处理系统主入口"""

import asyncio

from langchain_openai import ChatOpenAI

from agent.contract_agent import SalesContractAgent
from ai.config import config

async def main():
    """主函数：测试合同处理工作流"""
    # 检查配置参数
    if not config.LLM:
        raise ValueError("LLM model is not configured")
    if not config.LLM_API_KEY:
        raise ValueError("LLM API key is not configured")
    if not config.LLM_BASE_URL:
        raise ValueError("LLM base URL is not configured")

    # 初始化 LLM
    llm = ChatOpenAI(
        model=config.LLM,
        temperature=config.TEMPERATURE,
        top_p=config.TOP_P,
        api_key=config.LLM_API_KEY,
        base_url=config.LLM_BASE_URL,
    )

    # 创建合同智能体
    agent = SalesContractAgent(model=llm)

    # 测试合同处理工作流
    test_file_path = "test_doc/汽车销售买卖合同.pdf"
    print(f"测试文件: {test_file_path}")
    print("正在执行合同处理工作流...")

    # 执行工作流
    result_json = await agent.execute(test_file_path)

    print("\n处理结果:")
    print(result_json)


if __name__ == "__main__":
    asyncio.run(main())
