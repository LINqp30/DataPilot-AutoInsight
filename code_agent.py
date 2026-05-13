"""DataPilot Agent 2.0 代码生成智能体。"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

import matplotlib
import matplotlib.font_manager as font_manager
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

from config import AppConfig
from sandbox import Sandbox


class CodeAgent:
    """负责生成分析代码并通过沙箱执行。"""

    def __init__(self, config: AppConfig) -> None:
        """初始化代码智能体。"""
        self.config = config
        self.sandbox = Sandbox()
        matplotlib.use("Agg")
        self._configure_chart_fonts()

    def process(self, data_result: dict, query: str, insight_result: dict | None = None) -> dict:
        """根据查询生成图表分析结果。"""
        if data_result.get("status") == "error":
            return data_result

        dataframe = data_result.get("dataframe")
        if dataframe is None or dataframe.empty:
            return {
                "status": "error",
                "message": "数据为空，无法生成图表",
            }

        numeric_columns = list(dataframe.select_dtypes(include="number").columns)
        if not numeric_columns:
            return {
                "status": "error",
                "message": "缺少可用于绘图的数值列",
            }

        selected_columns = self._select_numeric_columns(numeric_columns, query, insight_result)
        chart_types = self._select_chart_types(data_result, insight_result)
        self.config.chart_dir.mkdir(parents=True, exist_ok=True)

        chart_paths: list[str] = []
        generated_code: list[str] = []
        for chart_type in chart_types:
            chart_path = self._build_chart_path(query, chart_type)
            code = self._build_chart_code(chart_type, selected_columns, data_result, dataframe.shape[0])
            execution_result = self.sandbox.execute(
                code,
                {
                    "dataframe": dataframe.copy(),
                    "chart_path": chart_path,
                    "plt": plt,
                    "pd": pd,
                    "sns": sns,
                },
            )
            if execution_result["status"] == "error":
                return execution_result
            chart_paths.append(str(chart_path))
            generated_code.append(code)

        return {
            "status": "success",
            "generated_code": "\n\n".join(generated_code),
            "chart_paths": chart_paths,
            "insights": self._build_insights(data_result, selected_columns, query, chart_types),
        }

    def _configure_chart_fonts(self) -> None:
        """配置图表中文字体。"""
        for font_path in self._get_chart_font_paths():
            if font_path.exists():
                font_manager.fontManager.addfont(str(font_path))
                font_name = font_manager.FontProperties(fname=str(font_path)).get_name()
                plt.rcParams["font.sans-serif"] = [font_name, "DejaVu Sans"]
                break
        plt.rcParams["axes.unicode_minus"] = False

    def _get_chart_font_paths(self) -> list[Path]:
        """返回图表可用中文字体路径。"""
        return [
            Path("C:/Windows/Fonts/msyh.ttc"),
            Path("C:/Windows/Fonts/simhei.ttf"),
            Path("C:/Windows/Fonts/simsun.ttc"),
        ]

    def _select_numeric_columns(self, numeric_columns: list[str], query: str, insight_result: dict | None) -> list[str]:
        """根据查询选择最相关的数值列。"""
        query = query or ""
        targeted = [column for column in numeric_columns if self._normalize_column_name(column) in query]
        if insight_result:
            targeted.extend([column for column in insight_result.get("target_columns", []) if column in numeric_columns])
        ordered: list[str] = []
        for column in targeted + numeric_columns:
            if column not in ordered:
                ordered.append(column)
        return ordered[:3] or numeric_columns[:3]

    def _select_chart_types(self, data_result: dict, insight_result: dict | None) -> list[str]:
        """根据数据结构和洞察建议选择图表类型。"""
        allowed = list(self.config.default_chart_types)
        if insight_result and insight_result.get("chart_types"):
            allowed = [chart_type for chart_type in insight_result["chart_types"] if chart_type in self._supported_chart_types()]
        summary = data_result.get("summary", {})
        columns = summary.get("column_names", [])
        has_time = any(self._is_time_column(column) for column in columns)
        has_numeric = len([column for column in columns if column not in {"年份", "年度"}]) >= 2
        selected = ["line"] if has_time else []
        if "bar" in allowed:
            selected.append("bar")
        if "scatter" in allowed and has_numeric:
            selected.append("scatter")
        if "hist" in allowed:
            selected.append("hist")
        if "box" in allowed:
            selected.append("box")
        if "heatmap" in allowed and has_numeric:
            selected.append("heatmap")
        if not selected:
            selected = [chart_type for chart_type in allowed[:3]]
        ordered: list[str] = []
        for chart_type in selected:
            if chart_type not in ordered:
                ordered.append(chart_type)
        return ordered[:5]

    def _supported_chart_types(self) -> list[str]:
        """返回支持的图表类型。"""
        return ["line", "bar", "scatter", "hist", "box", "heatmap"]

    def _normalize_column_name(self, column: str) -> str:
        """去除字段名中的单位和括号内容。"""
        normalized = column.replace("（", "(").replace("）", ")")
        if "(" in normalized:
            normalized = normalized.split("(", maxsplit=1)[0]
        return normalized.strip()

    def _is_time_column(self, column: str) -> bool:
        """判断字段是否更像时间轴。"""
        return column.strip().lower() in {"year", "年份", "年度", "日期", "时间"}

    def _build_chart_path(self, query: str, chart_type: str) -> Path:
        """构建图表输出路径。"""
        safe_stem = "_".join(query.split()) or "analysis"
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        return self.config.chart_dir / f"{safe_stem}_{chart_type}_{timestamp}.png"

    def _build_chart_code(self, chart_type: str, selected_columns: list[str], data_result: dict, row_count: int) -> str:
        """生成图表代码。"""
        if chart_type == "heatmap":
            return self._build_heatmap_code(selected_columns)
        if chart_type == "hist":
            return self._build_hist_code(selected_columns[0])
        if chart_type == "box":
            return self._build_box_code(selected_columns[0])
        if chart_type == "scatter":
            x_column = self._pick_time_like_column(data_result, selected_columns)
            y_column = selected_columns[0]
            if len(selected_columns) > 1:
                y_column = selected_columns[1]
            return self._build_scatter_code(x_column, y_column)
        if chart_type == "bar":
            return self._build_bar_code(selected_columns[0])
        return self._build_line_code(selected_columns[0], row_count)

    def _pick_time_like_column(self, data_result: dict, selected_columns: list[str]) -> str:
        """优先返回时间列，否则返回首个指标列。"""
        for column in data_result.get("summary", {}).get("column_names", []):
            if self._is_time_column(column):
                return column
        return selected_columns[0]

    def _build_line_code(self, numeric_column: str, row_count: int) -> str:
        return (
            "series = dataframe["
            + repr(numeric_column)
            + "]\n"
            "x_values = dataframe.index\n"
            "fig, ax = plt.subplots(figsize=(10, 5.5), facecolor='#F8FAFC')\n"
            "ax.set_facecolor('#FFFFFF')\n"
            "series.plot(kind='line', marker='o', linewidth=2.8, markersize=6, color='#2563EB', ax=ax)\n"
            "ax.fill_between(x_values, series, alpha=0.12, color='#2563EB')\n"
            "ax.set_title(" + repr(f"{numeric_column} 趋势变化") + ", fontsize=16, fontweight='bold', pad=14)\n"
            "ax.set_xlabel('样本序号', fontsize=11)\n"
            "ax.set_ylabel(" + repr(numeric_column) + ", fontsize=11)\n"
            "ax.grid(True, linestyle='--', linewidth=0.7, alpha=0.35)\n"
            "ax.spines[['top', 'right']].set_visible(False)\n"
            f"ax.annotate(f'最新值：{{series.iloc[-1]:,.2f}}', xy=({row_count - 1}, series.iloc[-1]), xytext=(-80, 20), textcoords='offset points', arrowprops={{'arrowstyle': '->', 'color': '#64748B'}}, fontsize=10)\n"
            "fig.tight_layout()\n"
            "fig.savefig(chart_path, dpi=180, bbox_inches='tight')\n"
            "plt.close(fig)\n"
        )

    def _build_bar_code(self, numeric_column: str) -> str:
        return (
            "series = dataframe["
            + repr(numeric_column)
            + "]\n"
            "fig, ax = plt.subplots(figsize=(10, 5.5), facecolor='#F8FAFC')\n"
            "colors = sns.color_palette('Blues')\n"
            "ax = series.plot(kind='bar', color=colors, edgecolor='#1E3A8A', linewidth=0.4, ax=ax)\n"
            "ax.set_title(" + repr(f"{numeric_column} 对比柱状图") + ", fontsize=16, fontweight='bold', pad=14)\n"
            "ax.set_xlabel('样本序号', fontsize=11)\n"
            "ax.set_ylabel(" + repr(numeric_column) + ", fontsize=11)\n"
            "ax.grid(axis='y', linestyle='--', linewidth=0.7, alpha=0.35)\n"
            "ax.spines[['top', 'right']].set_visible(False)\n"
            "fig.tight_layout()\n"
            "fig.savefig(chart_path, dpi=180, bbox_inches='tight')\n"
            "plt.close(fig)\n"
        )

    def _build_scatter_code(self, x_column: str, y_column: str) -> str:
        return (
            "fig, ax = plt.subplots(figsize=(10, 5.5), facecolor='#F8FAFC')\n"
            "sns.regplot(data=dataframe, x="
            + repr(x_column)
            + ", y="
            + repr(y_column)
            + ", ax=ax, color='#0F766E', scatter_kws={'s': 56, 'alpha': 0.78, 'edgecolor': '#134E4A'}, line_kws={'linewidth': 2.2, 'color': '#F97316'})\n"
            "ax.set_title(" + repr(f"{x_column} 与 {y_column} 关系散点图") + ", fontsize=16, fontweight='bold', pad=14)\n"
            "ax.set_xlabel(" + repr(x_column) + ", fontsize=11)\n"
            "ax.set_ylabel(" + repr(y_column) + ", fontsize=11)\n"
            "ax.grid(True, linestyle='--', linewidth=0.7, alpha=0.35)\n"
            "ax.spines[['top', 'right']].set_visible(False)\n"
            "fig.tight_layout()\n"
            "fig.savefig(chart_path, dpi=180, bbox_inches='tight')\n"
            "plt.close(fig)\n"
        )

    def _build_hist_code(self, numeric_column: str) -> str:
        return (
            "series = dataframe["
            + repr(numeric_column)
            + "]\n"
            "fig, ax = plt.subplots(figsize=(10, 5.5), facecolor='#F8FAFC')\n"
            "sns.histplot(series, bins=12, kde=True, color='#7C3AED', edgecolor='white', ax=ax)\n"
            "ax.axvline(series.mean(), color='#F97316', linestyle='--', linewidth=2, label=f'均值：{series.mean():,.2f}')\n"
            "ax.set_title(" + repr(f"{numeric_column} 分布直方图") + ", fontsize=16, fontweight='bold', pad=14)\n"
            "ax.set_xlabel(" + repr(numeric_column) + ", fontsize=11)\n"
            "ax.set_ylabel('频数', fontsize=11)\n"
            "ax.legend(frameon=False)\n"
            "ax.grid(axis='y', linestyle='--', linewidth=0.7, alpha=0.35)\n"
            "ax.spines[['top', 'right']].set_visible(False)\n"
            "fig.tight_layout()\n"
            "fig.savefig(chart_path, dpi=180, bbox_inches='tight')\n"
            "plt.close(fig)\n"
        )

    def _build_box_code(self, numeric_column: str) -> str:
        return (
            "series = dataframe["
            + repr(numeric_column)
            + "]\n"
            "fig, ax = plt.subplots(figsize=(8, 5.5), facecolor='#F8FAFC')\n"
            "sns.boxplot(y=series, color='#38BDF8', width=0.35, linewidth=1.5, ax=ax)\n"
            "sns.stripplot(y=series, color='#0F172A', alpha=0.55, size=4, ax=ax)\n"
            "ax.set_title(" + repr(f"{numeric_column} 箱线图与离散点") + ", fontsize=16, fontweight='bold', pad=14)\n"
            "ax.set_ylabel(" + repr(numeric_column) + ", fontsize=11)\n"
            "ax.grid(axis='y', linestyle='--', linewidth=0.7, alpha=0.35)\n"
            "ax.spines[['top', 'right']].set_visible(False)\n"
            "fig.tight_layout()\n"
            "fig.savefig(chart_path, dpi=180, bbox_inches='tight')\n"
            "plt.close(fig)\n"
        )

    def _build_heatmap_code(self, selected_columns: list[str]) -> str:
        columns_repr = repr(selected_columns[:4])
        return (
            f"corr = dataframe[{columns_repr}].corr(numeric_only=True)\n"
            "fig, ax = plt.subplots(figsize=(8, 6.5), facecolor='#F8FAFC')\n"
            "sns.heatmap(corr, annot=True, cmap='RdBu_r', center=0, fmt='.2f', linewidths=0.6, linecolor='white', square=True, ax=ax)\n"
            "ax.set_title('指标相关性热力图', fontsize=16, fontweight='bold', pad=14)\n"
            "fig.tight_layout()\n"
            "fig.savefig(chart_path, dpi=180, bbox_inches='tight')\n"
            "plt.close(fig)\n"
        )

    def _build_insights(self, data_result: dict, selected_columns: list[str], query: str, chart_types: list[str]) -> list[str]:
        """生成基础图表分析结论。"""
        summary = data_result.get("summary", {})
        return [
            f"已自动生成 {len(chart_types)} 张图表，涵盖：{', '.join(chart_types)}。",
            f"重点分析字段：{', '.join(selected_columns)}。",
            f"当前数据包含 {summary.get('rows', 0)} 行、{summary.get('columns', 0)} 列。",
            f"分析任务：{query}",
        ]
