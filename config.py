"""DataPilot Agent 2.0 配置管理。"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class AppConfig:
    """集中管理项目运行配置。"""

    project_root: Path = field(default_factory=lambda: Path(r"E:\数据分析项目"))
    output_dir: Path = field(default_factory=lambda: Path(r"E:\数据分析项目\outputs"))
    chart_dir: Path = field(default_factory=lambda: Path(r"E:\数据分析项目\outputs\charts"))
    report_dir: Path = field(default_factory=lambda: Path(r"E:\数据分析项目\outputs\reports"))
    log_dir: Path = field(default_factory=lambda: Path(r"E:\数据分析项目\logs"))
    sqlite_path: Path = field(default_factory=lambda: Path(r"E:\数据分析项目\memory.db"))
    chroma_dir: Path = field(default_factory=lambda: Path(r"E:\数据分析项目\chroma_store"))
    supported_file_extensions: tuple[str, ...] = (".csv", ".xlsx", ".xls")
    csv_encoding_candidates: tuple[str, ...] = ("utf-8-sig", "utf-8", "gbk", "gb18030")
    default_chart_types: tuple[str, ...] = ("line", "bar", "scatter", "hist", "box")
    report_preview_rows: int = 10
    claude_model: str = "claude-opus-4-7"
    enable_claude: bool = field(default_factory=lambda: bool(os.getenv("ANTHROPIC_API_KEY")))

    def to_dict(self) -> dict:
        """导出适合展示的配置字典。"""
        return {
            "project_root": str(self.project_root),
            "output_dir": str(self.output_dir),
            "chart_dir": str(self.chart_dir),
            "report_dir": str(self.report_dir),
            "log_dir": str(self.log_dir),
            "sqlite_path": str(self.sqlite_path),
            "chroma_dir": str(self.chroma_dir),
            "supported_file_extensions": list(self.supported_file_extensions),
            "csv_encoding_candidates": list(self.csv_encoding_candidates),
            "default_chart_types": list(self.default_chart_types),
            "report_preview_rows": self.report_preview_rows,
            "claude_model": self.claude_model,
            "enable_claude": self.enable_claude,
        }
