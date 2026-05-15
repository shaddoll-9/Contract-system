"""合同智能体"""

# pylint: disable=broad-except

import traceback
from typing import TypedDict
import json
import re

from langchain_core.prompts import PromptTemplate
from langgraph.graph import StateGraph, START, END

from common.ocr import FileOcr, OcrErrorCode


class SalesContractState(TypedDict):
    """销售合同智能体状态"""

    contract_path: str  # 合同文件路径
    contract_text: str  # 合同文本内容
    extract_info: str  # 提取的合同信息，json字符串
    retry_count: int  # 重试次数
    error: str  # 错误信息，用于记录重试失败的原因


class SalesContractAgent:
    """销售合同智能体"""

    def __init__(self, model):
        """初始化销售合同智能体"""

        # 初始化llm
        try:
            self.model = model
            self.graph = StateGraph(SalesContractState)
            # 添加节点
            self.graph.add_node("contract_file_orc", self.contract_file_orc)
            self.graph.add_node("contract_str_judge", self.contract_str_judge)
            self.graph.add_node("extract_contract", self.extract_contract)
            self.graph.add_node("extract_info_judge", self.extract_info_judge)
            # 添加边
            self.graph.add_edge(START, "contract_file_orc")
            self.graph.add_edge("contract_file_orc", "contract_str_judge")
            # 添加条件边：根据错误和重试次数决定下一步
            self.graph.add_conditional_edges(
                "contract_str_judge",
                lambda state: (
                    END
                    if (state.get("error") and state.get("retry_count") >= 3)
                    else (
                        "contract_file_orc"
                        if state.get("error")
                        else "extract_contract"
                    )
                ),
            )
            self.graph.add_edge("extract_contract", "extract_info_judge")
            # 添加条件边：根据错误和重试次数决定下一步
            self.graph.add_conditional_edges(
                "extract_info_judge",
                lambda state: (
                    END
                    if (state.get("error") and state.get("retry_count") >= 3)
                    else ("extract_contract" if state.get("error") else END)
                ),
            )
            # 编译图
            self.workflow = self.graph.compile()

        except Exception:
            traceback.print_exc()
            raise

    async def contract_file_orc(self, state: SalesContractState) -> SalesContractState:
        """合同文件ocr处理"""
        contract_path = state["contract_path"]
        contract_text, ocr_error_code = await FileOcr.ocr_to_str(contract_path)
        if ocr_error_code != OcrErrorCode.SUCCESS:
            raise ValueError(f"OCR error: {ocr_error_code}")
        state["contract_text"] = contract_text
        return state

    def _handle_retry(
        self, state: SalesContractState, retry_node: str, error_msg: str
    ) -> str:
        """处理重试逻辑的辅助方法"""
        if state["retry_count"] >= 3:
            state["error"] = error_msg
            return END
        state["retry_count"] += 1
        return retry_node

    async def contract_str_judge(self, state: SalesContractState) -> SalesContractState:
        """判断合同文本是否为销售合同"""
        contract_text = state["contract_text"]

        if not contract_text or not contract_text.strip():
            if state["retry_count"] >= 3:
                state["error"] = "合同文本为空"
            else:
                state["retry_count"] += 1
            return state

        prompt = PromptTemplate(
            input_variables=["contract_text"],
            template=""""
            判断文本是否为销售合同：

            你的回复必须为单一的bool类型，True或False，不能有任何其他内容。

            例如：
            - 文本为销售合同，回复为True
            - 文本为非销售合同，回复为False

            文本内容如下：
            =========================================
            {contract_text},
            =========================================
            """,
        )
        chain = prompt | self.model
        is_sales_contract = await chain.ainvoke({"contract_text": contract_text})
        is_sales_contract = is_sales_contract.content.strip()

        if is_sales_contract == "True":
            state["error"] = ""
        else:
            if state["retry_count"] >= 3:
                state["error"] = "文件不是销售合同"
            else:
                state["retry_count"] += 1

        return state

    async def extract_contract(self, state: SalesContractState) -> SalesContractState:
        """从合同中提取信息"""

        prompt = PromptTemplate(
            input_variables=["contract_text"],
            template="""
            从下面的销售合同中提取信息：

            提取后的信息格式为json格式:
            {{
                "contract_name": "合同名称",
                "party_a": "甲方名称",
                "party_b": "乙方名称",
                "contract_amount": "合同金额",
                "signing_date": "合同签订日期"
            }}

            格式要求：
            - contract_amount 必须为货币格式，以¥开头，例如：¥10000.00 或 ¥12,345.67
            - signing_date 必须为YYYY-MM-DD格式，例如：2024-01-15

            你的返回结果必须为纯的json格式字符，不得有任何前后缀，更不得包含其他任何内容。

            销售合同内容如下：
            =========================================
            {contract_text}
            =========================================
            """,
        )

        chain = prompt | self.model
        contract_text = state["contract_text"]
        extract_info = await chain.ainvoke({"contract_text": contract_text})
        extract_info = extract_info.content.strip()
        state["extract_info"] = extract_info
        return state

    async def extract_info_judge(self, state: SalesContractState) -> SalesContractState:
        """判断提取的信息是否为json格式，以及信息是否完整包含所有字段"""
        extract_info = state["extract_info"]
        required_fields = [
            "contract_name",
            "party_a",
            "party_b",
            "contract_amount",
            "signing_date",
        ]

        # 检查提取信息是否为空
        if not extract_info or not extract_info.strip():
            if state["retry_count"] >= 3:
                state["error"] = "提取信息为空"
            else:
                state["retry_count"] += 1
            return state

        try:
            # 尝试解析 JSON
            info_json = json.loads(extract_info)

            # 检查是否为字典类型
            if not isinstance(info_json, dict):
                if state["retry_count"] >= 3:
                    state["error"] = "提取信息不是JSON格式"
                else:
                    state["retry_count"] += 1
                return state

            # 检查是否包含所有必需字段
            missing_fields = [
                field for field in required_fields if field not in info_json
            ]
            if missing_fields:
                if state["retry_count"] >= 3:
                    state["error"] = f"提取信息缺少字段: {', '.join(missing_fields)}"
                else:
                    state["retry_count"] += 1
                return state

            # 检查字段值是否为空
            empty_fields = [
                field
                for field in required_fields
                if not str(info_json.get(field, "")).strip()
            ]
            if empty_fields:
                if state["retry_count"] >= 3:
                    state["error"] = f"提取信息字段值为空: {', '.join(empty_fields)}"
                else:
                    state["retry_count"] += 1
                return state

            # 验证合同金额格式（以¥开头）
            amount = info_json.get("contract_amount", "")
            if not str(amount).strip().startswith("¥"):
                if state["retry_count"] >= 3:
                    state["error"] = "提取信息合同金额格式错误，必须以¥开头"
                else:
                    state["retry_count"] += 1
                return state

            # 验证日期格式（YYYY-MM-DD）
            date = info_json.get("signing_date", "")
            if not re.match(r"^\d{4}-\d{2}-\d{2}$", str(date).strip()):
                if state["retry_count"] >= 3:
                    state["error"] = (
                        "提取信息合同签订日期格式错误，必须为YYYY-MM-DD格式"
                    )
                else:
                    state["retry_count"] += 1
                return state

            # 所有检查通过
            state["error"] = ""
            return state

        except json.JSONDecodeError:
            if state["retry_count"] >= 3:
                state["error"] = "提取信息JSON解析失败"
            else:
                state["retry_count"] += 1
            return state
        except Exception as e:
            if state["retry_count"] >= 3:
                state["error"] = f"提取信息验证失败: {str(e)}"
            else:
                state["retry_count"] += 1
            return state

    async def execute(self, contract_path: str) -> str:
        """
        执行整个合同处理工作流，输出JSON字符串
        :param contract_path: 合同文件路径
        :return: JSON字符串，包含提取的合同信息或错误信息
        """
        # 初始化状态
        initial_state: SalesContractState = {
            "contract_path": contract_path,
            "contract_text": "",
            "extract_info": "",
            "retry_count": 0,
            "error": "",
        }

        # 执行工作流
        result = await self.workflow.ainvoke(initial_state)

        # 构建输出JSON
        output = {
            "success": not result.get("error"),
            "error": result.get("error", ""),
            "contract_info": result.get("extract_info", ""),
        }

        return json.dumps(output, ensure_ascii=False, indent=2)
