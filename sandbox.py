"""DataPilot Agent 2.0 安全沙箱。"""

from __future__ import annotations

from typing import Any


FORBIDDEN_PATTERNS = (
    "os.system",
    "subprocess",
    "eval",
    "rmtree",
    "__import__",
)


class Sandbox:
    """负责校验和执行受限 Python 代码。"""

    def validate_code(self, code: str) -> dict:
        """校验待执行代码是否触碰安全红线。"""
        for pattern in FORBIDDEN_PATTERNS:
            if pattern in code:
                return {
                    "status": "error",
                    "message": f"代码包含禁止内容: {pattern}",
                }
        return {"status": "success"}

    def execute(self, code: str, context: dict[str, Any]) -> dict:
        """执行通过校验的受限代码。"""
        validation = self.validate_code(code)
        if validation["status"] == "error":
            return validation

        local_context = dict(context)
        try:
            exec(code, {"__builtins__": {}}, local_context)
        except Exception as error:  # noqa: BLE001
            return {
                "status": "error",
                "message": f"沙箱执行失败: {error}",
            }

        return {
            "status": "success",
            "context": local_context,
        }
