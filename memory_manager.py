"""DataPilot Agent 2.0 共享记忆管理。"""

from __future__ import annotations

from pathlib import Path

from config import AppConfig


class MemoryManager:
    """负责保存和统计历史分析记录。"""

    def __init__(self, config: AppConfig) -> None:
        """初始化共享记忆管理器。"""
        self.config = config
        self._history: list[dict] = []

    def save_run_summary(self, file_path: Path, query: str, data_result: dict) -> dict:
        """保存一次分析运行的摘要信息。"""
        self._history.append(
            {
                "file_path": str(file_path),
                "query": query,
                "summary": data_result.get("summary", {}),
            }
        )
        return {"status": "success", "count": len(self._history)}

    def get_stats(self) -> dict:
        """返回当前内存中的运行统计。"""
        return {
            "status": "success",
            "stats": {
                "run_count": len(self._history),
            },
        }
