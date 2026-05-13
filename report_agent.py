"""DataPilot Agent 2.0 报告生成智能体。"""

from __future__ import annotations

import io
import logging
from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime
from pathlib import Path
from typing import Any

from fpdf import FPDF

from config import AppConfig

REPORT_SECTIONS = ["报告封面", "数据概况", "字段信息", "数据预览", "数值统计", "图表结果", "分析结论"]


class ReportAgent:
    """负责汇总分析结果并生成 PDF 报告。"""

    def __init__(self, config: AppConfig) -> None:
        """初始化报告智能体。"""
        self.config = config

    def process(self, data_result: dict, code_result: dict, query: str) -> dict:
        """生成报告输出信息。"""
        if data_result.get("status") == "error":
            return data_result
        if code_result.get("status") == "error":
            return code_result

        chart_paths = [Path(path) for path in code_result.get("chart_paths", [])]
        for chart_path in chart_paths:
            if not chart_path.exists():
                return {
                    "status": "error",
                    "message": "图表文件不存在，无法生成报告",
                    "chart_path": str(chart_path),
                }

        self.config.report_dir.mkdir(parents=True, exist_ok=True)
        report_path = self.config.report_dir / f"report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
        self._build_pdf(report_path, data_result, code_result, query, chart_paths)
        return {
            "status": "success",
            "report_path": str(report_path),
            "query": query,
            "summary": data_result.get("summary", {}),
            "insights": code_result.get("insights", []),
            "sections": REPORT_SECTIONS,
            "chart_count": len(chart_paths),
        }

    def _build_pdf(
        self,
        report_path: Path,
        data_result: dict,
        code_result: dict,
        query: str,
        chart_paths: list[Path],
    ) -> None:
        """生成中文多页 PDF 报告。"""
        pdf = FPDF()
        pdf.set_auto_page_break(auto=True, margin=15)
        pdf.add_page()

        font_family = self._configure_font(pdf)
        self._write_cover(pdf, font_family, query)
        self._write_summary_section(pdf, font_family, data_result, chart_paths)
        self._write_field_section(pdf, font_family, data_result)
        self._write_preview_section(pdf, font_family, data_result)
        self._write_numeric_summary_section(pdf, font_family, data_result)
        self._write_chart_section(pdf, font_family, chart_paths)
        self._write_insight_section(pdf, font_family, code_result)

        self._quiet_pdf_output(pdf, report_path)

    def _write_cover(self, pdf: FPDF, font_family: str, query: str) -> None:
        """写入报告封面。"""
        pdf.set_font(font_family, size=18)
        pdf.cell(0, 12, self._encode_text(font_family, "DataPilot AutoInsight 中文数据分析报告"), new_x="LMARGIN", new_y="NEXT")
        pdf.ln(4)
        self._write_line(pdf, font_family, f"分析需求：{query}")
        self._write_line(pdf, font_family, f"生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    def _write_summary_section(self, pdf: FPDF, font_family: str, data_result: dict, chart_paths: list[Path]) -> None:
        """写入数据概况。"""
        summary = data_result.get("summary", {})
        self._write_heading(pdf, font_family, "一、数据概况")
        self._write_line(pdf, font_family, f"文件路径：{data_result.get('file_path', '-')}")
        self._write_line(pdf, font_family, f"文件类型：{data_result.get('file_type', '-')}")
        self._write_line(pdf, font_family, f"文件编码：{data_result.get('encoding') or '-'}")
        self._write_line(pdf, font_family, f"数据规模：{summary.get('rows', 0)} 行，{summary.get('columns', 0)} 列")
        self._write_line(pdf, font_family, f"图表数量：{len(chart_paths)} 张")

    def _write_field_section(self, pdf: FPDF, font_family: str, data_result: dict) -> None:
        """写入字段信息表。"""
        summary = data_result.get("summary", {})
        dtypes = summary.get("dtypes", {})
        missing_values = summary.get("missing_values", {})
        self._write_heading(pdf, font_family, "二、字段信息")
        self._write_table(pdf, font_family, ["字段", "类型", "缺失值"], [[column, dtypes.get(column, "-"), missing_values.get(column, 0)] for column in summary.get("column_names", [])])

    def _write_preview_section(self, pdf: FPDF, font_family: str, data_result: dict) -> None:
        """写入数据预览表。"""
        dataframe = data_result.get("dataframe")
        self._write_heading(pdf, font_family, "三、数据预览")
        if dataframe is None:
            self._write_line(pdf, font_family, "暂无可预览数据")
            return
        preview = dataframe.head(self.config.report_preview_rows)
        rows = [[self._format_value(value) for value in row] for row in preview.values.tolist()]
        self._write_table(pdf, font_family, [str(column) for column in preview.columns], rows)

    def _write_numeric_summary_section(self, pdf: FPDF, font_family: str, data_result: dict) -> None:
        """写入数值统计表。"""
        numeric_summary = data_result.get("summary", {}).get("numeric_summary", {})
        self._write_heading(pdf, font_family, "四、数值统计")
        rows = []
        for column, stats in numeric_summary.items():
            rows.append([
                column,
                self._format_value(stats.get("mean", "-")),
                self._format_value(stats.get("min", "-")),
                self._format_value(stats.get("max", "-")),
            ])
        self._write_table(pdf, font_family, ["字段", "均值", "最小值", "最大值"], rows or [["暂无", "-", "-", "-"]])

    def _write_chart_section(self, pdf: FPDF, font_family: str, chart_paths: list[Path]) -> None:
        """写入图表结果。"""
        self._write_heading(pdf, font_family, "五、图表结果")
        for index, chart_path in enumerate(chart_paths, start=1):
            self._write_line(pdf, font_family, f"图表 {index}：{chart_path.name}")
            self._try_embed_chart(pdf, chart_path)

    def _write_insight_section(self, pdf: FPDF, font_family: str, code_result: dict) -> None:
        """写入分析结论。"""
        self._write_heading(pdf, font_family, "六、分析结论")
        for index, item in enumerate(code_result.get("insights", []), start=1):
            self._write_line(pdf, font_family, f"{index}. {item}")

    def _write_heading(self, pdf: FPDF, font_family: str, text: str) -> None:
        """写入章节标题。"""
        pdf.ln(4)
        pdf.set_font(font_family, size=14)
        pdf.cell(0, 10, self._encode_text(font_family, text), new_x="LMARGIN", new_y="NEXT")

    def _write_line(self, pdf: FPDF, font_family: str, text: str) -> None:
        """按行写入 PDF 内容。"""
        pdf.set_font(font_family, size=10)
        safe_text = self._clip_text(str(text), 52)
        pdf.cell(0, 7, self._encode_text(font_family, safe_text), new_x="LMARGIN", new_y="NEXT")

    def _write_table(self, pdf: FPDF, font_family: str, headers: list[str], rows: list[list[Any]]) -> None:
        """写入简单中文表格。"""
        if not headers:
            return
        safe_headers = headers[:6]
        safe_rows = rows[: self.config.report_preview_rows]
        cell_width = max(24, min(42, 180 / len(safe_headers)))
        pdf.set_font(font_family, size=8)
        for header in safe_headers:
            pdf.cell(cell_width, 7, self._encode_text(font_family, self._clip_text(str(header), 14)), border=1)
        pdf.ln()
        for row in safe_rows:
            for value in row[: len(safe_headers)]:
                pdf.cell(cell_width, 7, self._encode_text(font_family, self._clip_text(str(value), 14)), border=1)
            pdf.ln()

    def _try_embed_chart(self, pdf: FPDF, chart_path: Path) -> None:
        """尝试嵌入图表图片。"""
        try:
            pdf.image(str(chart_path), w=170)
        except Exception:  # noqa: BLE001
            return

    def _configure_font(self, pdf: FPDF) -> str:
        """为 PDF 配置可用字体。"""
        for font_path in self._get_candidate_fonts():
            if font_path.exists():
                self._quiet_add_font(pdf, font_path)
                return "CustomFont"
        return "Helvetica"

    def _get_candidate_fonts(self) -> list[Path]:
        """返回可能支持中文的字体路径。"""
        return [
            Path("C:/Windows/Fonts/msyh.ttc"),
            Path("C:/Windows/Fonts/simhei.ttf"),
            Path("C:/Windows/Fonts/simsun.ttc"),
        ]

    def _quiet_add_font(self, pdf: FPDF, font_path: Path) -> None:
        """静默加载字体。"""
        logger = logging.getLogger("fontTools.subset")
        previous_level = logger.level
        logger.setLevel(logging.ERROR)
        try:
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                pdf.add_font("CustomFont", "", str(font_path))
        finally:
            logger.setLevel(previous_level)

    def _quiet_pdf_output(self, pdf: FPDF, report_path: Path) -> None:
        """静默输出 PDF 文件。"""
        logger = logging.getLogger("fontTools.subset")
        previous_level = logger.level
        logger.setLevel(logging.ERROR)
        try:
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                pdf.output(str(report_path))
        finally:
            logger.setLevel(previous_level)

    def _format_value(self, value: object) -> str:
        """格式化表格单元格值。"""
        if isinstance(value, float):
            return f"{value:.2f}"
        return str(value)

    def _clip_text(self, text: str, max_length: int) -> str:
        """裁剪过长表格文本。"""
        return text if len(text) <= max_length else text[: max_length - 1] + "…"

    def _encode_text(self, font_family: str, text: str) -> str:
        """在无中文字体时回退为可写入 PDF 的文本。"""
        if font_family != "Helvetica":
            return text
        return text.encode("latin-1", errors="replace").decode("latin-1")
