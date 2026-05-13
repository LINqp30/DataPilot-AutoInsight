"""DataPilot Agent 2.0 总调度智能体。"""

from __future__ import annotations

from pathlib import Path

from code_agent import CodeAgent
from config import AppConfig
from data_agent import DataAgent
from insight_agent import InsightAgent
from memory_manager import MemoryManager
from report_agent import ReportAgent


class OrchestratorAgent:
    """负责协调整个多智能体数据分析流程。"""

    def __init__(self) -> None:
        """初始化总调度智能体。"""
        self.config = AppConfig()
        self.memory_manager = MemoryManager(self.config)
        self.data_agent = DataAgent(self.config)
        self.insight_agent = InsightAgent(self.config)
        self.code_agent = CodeAgent(self.config)
        self.report_agent = ReportAgent(self.config)

    def process(self, file_path: Path, query: str, chart_types: list[str] | None = None) -> dict:
        """执行端到端的数据分析流程。"""
        data_result = self.data_agent.process(file_path)
        if data_result["status"] == "error":
            return data_result

        insight_result = self.insight_agent.process(data_result, query, chart_types)
        if insight_result["status"] == "error":
            return insight_result

        code_result = self.code_agent.process(data_result, query, insight_result)
        if code_result["status"] == "error":
            return code_result

        report_result = self.report_agent.process(data_result, code_result, query)
        if report_result["status"] == "error":
            return report_result

        memory_result = self.memory_manager.save_run_summary(file_path, query, data_result)
        if memory_result["status"] == "error":
            return memory_result

        return {
            "status": "success",
            "data": data_result,
            "insight": insight_result,
            "analysis": code_result,
            "report": report_result,
        }

    def show_config(self) -> dict:
        """返回当前配置摘要。"""
        return {
            "status": "success",
            "config": self.config.to_dict(),
        }

    def show_stats(self) -> dict:
        """返回历史运行统计。"""
        return self.memory_manager.get_stats()
