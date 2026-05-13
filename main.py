"""DataPilot Agent 2.0 主程序入口。"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

from orchestrator_agent import OrchestratorAgent


def parse_arguments() -> argparse.Namespace:
    """解析命令行参数。"""
    parser = argparse.ArgumentParser(description="DataPilot Agent 2.0 多智能体数据分析系统")
    parser.add_argument("-f", "--file", type=str, help="需要分析的数据文件路径")
    parser.add_argument("-q", "--query", type=str, help="自然语言分析需求")
    parser.add_argument("--charts", type=str, help="图表类型，多个类型用逗号分隔，例如 line,bar,hist")
    parser.add_argument("--auto", action="store_true", help="启用自动分析模式")
    parser.add_argument("--gui", action="store_true", help="启动图形界面")
    parser.add_argument("--config", action="store_true", help="显示当前配置")
    parser.add_argument("--stats", action="store_true", help="显示运行统计")
    return parser.parse_args()


def parse_chart_types(value: str | None) -> list[str] | None:
    """解析命令行图表类型。"""
    if not value:
        return None
    chart_types = [item.strip() for item in value.split(",") if item.strip()]
    return chart_types or None


def format_result_output(result: dict, args: argparse.Namespace) -> str:
    """将运行结果格式化为终端友好的文本。"""
    if args.config:
        return _format_config_output(result)

    if args.stats:
        return _format_stats_output(result)

    if result.get("status") == "error":
        return _format_error_output(result)

    return _format_success_output(result)


def _format_success_output(result: dict) -> str:
    """格式化成功分析结果。"""
    data = result.get("data", {})
    summary = data.get("summary", {})
    insight = result.get("insight", {})
    analysis = result.get("analysis", {})
    report = result.get("report", {})
    insights = analysis.get("insights", [])
    chart_paths = analysis.get("chart_paths", [])
    insight_lines = [f"{index}. {item}" for index, item in enumerate(insights, start=1)]

    lines = [
        f"运行状态: {result.get('status', 'unknown')}",
        f"分析模式: {insight.get('mode', '-')}",
        f"文件路径: {data.get('file_path', '-')}",
        f"文件类型: {data.get('file_type', '-')}",
        f"文件编码: {data.get('encoding') or '-'}",
        f"数据行数: {summary.get('rows', 0)}",
        f"数据列数: {summary.get('columns', 0)}",
        f"列名: {', '.join(summary.get('column_names', [])) or '-'}",
        f"报告路径: {report.get('report_path', '-')}",
        "图表路径:",
    ]
    lines.extend([f"- {path}" for path in chart_paths] or ["- 暂无图表"])
    lines.append("分析结论:")
    lines.extend(insight_lines or ["1. 暂无分析结论"])
    return "\n".join(lines)


def _format_error_output(result: dict) -> str:
    """格式化错误结果。"""
    lines = [
        f"运行状态: {result.get('status', 'error')}",
        f"错误信息: {result.get('message', '未知错误')}",
    ]
    if result.get("file_path"):
        lines.append(f"相关文件: {result['file_path']}")
    return "\n".join(lines)


def _format_config_output(result: dict) -> str:
    """格式化配置输出。"""
    config = result.get("config", {})
    lines = ["当前配置"]
    lines.extend(f"{key}: {value}" for key, value in config.items())
    return "\n".join(lines)


def _format_stats_output(result: dict) -> str:
    """格式化统计输出。"""
    stats = result.get("stats", {})
    lines = ["运行统计"]
    lines.extend(f"{key}: {value}" for key, value in stats.items())
    return "\n".join(lines)


def _configure_console_output(stream: Any) -> None:
    """尽量将终端输出切换为 UTF-8。"""
    reconfigure = getattr(stream, "reconfigure", None)
    if callable(reconfigure):
        reconfigure(encoding="utf-8")


def main() -> dict:
    """运行 DataPilot Agent 2.0 命令行程序。"""
    _configure_console_output(sys.stdout)
    args = parse_arguments()

    if args.gui:
        from gui_app import main as gui_main

        gui_main()
        return {"status": "success", "message": "图形界面已启动"}

    orchestrator = OrchestratorAgent()
    if args.config:
        result = orchestrator.show_config()
    elif args.stats:
        result = orchestrator.show_stats()
    elif args.file and args.query:
        result = orchestrator.process(Path(args.file), args.query, parse_chart_types(args.charts))
    else:
        result = {
            "status": "error",
            "message": "请提供 -f 数据文件和 -q 分析需求，或使用 --gui / --config / --stats。",
        }

    print(format_result_output(result, args))
    return result


if __name__ == "__main__":
    main()
