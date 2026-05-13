"""DataPilot Agent 2.0 Claude API 客户端封装。"""

from __future__ import annotations

import json

from config import AppConfig


class LLMClient:
    """负责调用 Claude API 生成智能分析建议。"""

    def __init__(self, config: AppConfig) -> None:
        """初始化 Claude API 客户端。"""
        self.config = config
        self._client = None

    def is_available(self) -> bool:
        """判断 Claude API 是否可用。"""
        return self.config.enable_claude

    def generate_json(self, system_prompt: str, user_payload: dict) -> dict:
        """调用 Claude API 并解析 JSON 响应。"""
        if not self.is_available():
            return {
                "status": "error",
                "message": "未配置 ANTHROPIC_API_KEY，已跳过 Claude API 调用",
            }

        try:
            import anthropic
        except ImportError:
            return {
                "status": "error",
                "message": "缺少 anthropic 依赖，请先执行 python -m pip install -r requirements.txt",
            }

        try:
            client = self._get_client(anthropic)
            response = client.messages.create(
                model=self.config.claude_model,
                max_tokens=4096,
                thinking={"type": "adaptive"},
                output_config={"effort": "high"},
                system=system_prompt,
                messages=[{"role": "user", "content": json.dumps(user_payload, ensure_ascii=False)}],
            )
            text = "".join(block.text for block in response.content if block.type == "text")
            return {
                "status": "success",
                "data": json.loads(text),
            }
        except Exception as error:  # noqa: BLE001
            return {
                "status": "error",
                "message": f"Claude API 调用失败: {error}",
            }

    def _get_client(self, anthropic_module: object) -> object:
        """延迟创建 Claude API 客户端。"""
        if self._client is None:
            self._client = anthropic_module.Anthropic(max_retries=3)
        return self._client
