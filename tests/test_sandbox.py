"""DataPilot Agent 沙箱测试。"""

from __future__ import annotations

from pathlib import Path

from sandbox import Sandbox


def test_validate_code_rejects_forbidden_pattern() -> None:
    """沙箱应当拦截危险代码模式。"""
    sandbox = Sandbox()

    result = sandbox.validate_code("os.system('dir')")

    assert result["status"] == "error"
    assert "os.system" in result["message"]


def test_execute_supports_injected_safe_context(tmp_path: Path) -> None:
    """沙箱应当允许执行注入的安全对象。"""
    sandbox = Sandbox()
    output_path = tmp_path / "chart.txt"
    code = "output_path.write_text('ok', encoding='utf-8')"

    result = sandbox.execute(code, {"output_path": output_path})

    assert result["status"] == "success"
    assert output_path.read_text(encoding="utf-8") == "ok"
