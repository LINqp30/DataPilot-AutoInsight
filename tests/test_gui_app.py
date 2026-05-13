"""DataPilot Agent 图形界面测试。"""

from __future__ import annotations

from gui_app import build_activity_application_copy, format_gui_result


def test_format_gui_result_success() -> None:
    """GUI 成功结果应当展示报告、图表和结论。"""
    result = {
        "status": "success",
        "data": {
            "summary": {"rows": 30, "columns": 4},
        },
        "insight": {
            "mode": "rules",
        },
        "analysis": {
            "chart_paths": ["chart_1.png", "chart_2.png"],
            "insights": ["趋势上升", "波动较小"],
        },
        "report": {
            "report_path": "report.pdf",
            "sections": ["报告封面", "数据概况", "分析结论"],
        },
    }

    output = format_gui_result(result)

    assert "运行状态：success" in output
    assert "分析模式：rules" in output
    assert "数据规模：30 行 × 4 列" in output
    assert "图表数量：2 张" in output
    assert "报告路径：report.pdf" in output
    assert "报告章节：报告封面, 数据概况, 分析结论" in output
    assert "- chart_1.png" in output
    assert "1. 趋势上升" in output
    assert "Xiaomi MiMo 100T 表单要点" in output
    assert "复制活动申请文案" in output
    assert "下一步建议" in output


def test_format_gui_result_success_without_charts() -> None:
    """GUI 成功结果没有图表时应当给出占位提示。"""
    result = {
        "status": "success",
        "data": {"summary": {"rows": 2, "columns": 1}},
        "analysis": {"chart_paths": [], "insights": []},
        "report": {"report_path": "report.pdf"},
    }

    output = format_gui_result(result)

    assert "图表数量：0 张" in output
    assert "- 暂无图表" in output
    assert "1. 暂无分析结论" in output


def test_format_gui_result_error() -> None:
    """GUI 错误结果应当展示错误信息和处理建议。"""
    result = {"status": "error", "message": "文件不存在", "file_path": "missing.csv"}

    output = format_gui_result(result)

    assert "运行状态：error" in output
    assert "错误信息：文件不存在" in output
    assert "处理建议：请重新选择本机存在的 CSV 或 Excel 文件。" in output
    assert "相关文件：missing.csv" in output




def test_build_activity_application_copy_includes_submission_evidence() -> None:
    """活动申请文案应当包含项目描述、模型用途和证明材料。"""
    result = {
        "status": "success",
        "data": {"summary": {"rows": 30, "columns": 4}},
        "insight": {"mode": "rules"},
        "analysis": {
            "chart_paths": ["chart_1.png", "chart_2.png"],
            "insights": ["人均食物年支出持续上升", "收入与食物支出同步变化"],
        },
        "report": {"report_path": "report.pdf"},
    }

    copy_text = build_activity_application_copy(result)

    assert "DataPilot AutoInsight" in copy_text
    assert "多 Agent 协作" in copy_text
    assert "MiMo API/Claude API" in copy_text
    assert "30 行、4 列" in copy_text
    assert "已生成 2 张图表" in copy_text
    assert "report.pdf" in copy_text
    assert "证明材料" in copy_text
