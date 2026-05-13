"""DataPilot Agent 2.0 洞察智能体。"""

from __future__ import annotations

from typing import Any

import pandas as pd

from config import AppConfig
from llm_client import LLMClient


class InsightAgent:
    """负责生成图表推荐和中文分析洞察。"""

    def __init__(self, config: AppConfig) -> None:
        """初始化洞察智能体。"""
        self.config = config
        self.llm_client = LLMClient(config)

    def process(self, data_result: dict, query: str, chart_types: list[str] | None = None) -> dict:
        """生成自动分析建议。"""
        if data_result.get("status") == "error":
            return data_result

        fallback = self._build_rule_based_plan(data_result, query, chart_types)
        if not self.config.enable_claude:
            return fallback

        llm_result = self.llm_client.generate_json(self._build_system_prompt(), self._build_payload(data_result, query, chart_types))
        if llm_result["status"] == "error":
            fallback["llm_warning"] = llm_result["message"]
            return fallback

        data = llm_result.get("data", {})
        return {
            "status": "success",
            "mode": "claude",
            "target_columns": data.get("target_columns") or fallback["target_columns"],
            "chart_types": data.get("chart_types") or fallback["chart_types"],
            "analysis_focus": data.get("analysis_focus") or fallback["analysis_focus"],
            "insights": data.get("insights") or fallback["insights"],
        }

    def _build_rule_based_plan(self, data_result: dict, query: str, chart_types: list[str] | None) -> dict:
        """生成规则兜底分析建议。"""
        summary = data_result.get("summary", {})
        dtypes = summary.get("dtypes", {})
        numeric_columns = [column for column, dtype in dtypes.items() if "int" in dtype or "float" in dtype]
        target_columns = self._select_target_columns(numeric_columns, query)
        selected_chart_types = chart_types or list(self.config.default_chart_types)
        return {
            "status": "success",
            "mode": "rules",
            "target_columns": target_columns,
            "chart_types": selected_chart_types,
            "analysis_focus": ["趋势变化", "增长幅度", "异常波动", "指标关系", "分布形态"],
            "insights": self._build_rule_based_insights(data_result, query, target_columns, numeric_columns),
        }

    def _build_rule_based_insights(self, data_result: dict, query: str, target_columns: list[str], numeric_columns: list[str]) -> list[str]:
        """基于数据本身生成中文业务洞察。"""
        dataframe = data_result.get("dataframe")
        summary = data_result.get("summary", {})
        if not isinstance(dataframe, pd.DataFrame) or dataframe.empty:
            return ["数据为空，无法生成自动洞察。"]

        insights = [
            f"本次分析围绕“{query}”展开，系统自动识别出 {len(numeric_columns)} 个可分析数值字段。",
            f"数据规模为 {summary.get('rows', 0)} 行、{summary.get('columns', 0)} 列，适合生成趋势、分布和指标关系图。",
        ]
        for column in target_columns[:2]:
            if column in dataframe.columns:
                insights.extend(self._describe_numeric_series(dataframe[column], column))
        if len(target_columns) >= 2 and all(column in dataframe.columns for column in target_columns[:2]):
            correlation = dataframe[target_columns[:2]].corr(numeric_only=True).iloc[0, 1]
            insights.append(f"{target_columns[0]} 与 {target_columns[1]} 的相关系数约为 {correlation:.2f}，可用于判断两个指标是否同步变化。")
        insights.append("系统已自动选择多种图表组合，便于从趋势、对比、分布和异常值角度交叉验证结论。")
        return insights

    def _describe_numeric_series(self, series: pd.Series, column: str) -> list[str]:
        """描述单个数值指标。"""
        clean_series = series.dropna()
        if clean_series.empty:
            return [f"{column} 全部为空，暂不参与洞察生成。"]
        first_value = float(clean_series.iloc[0])
        last_value = float(clean_series.iloc[-1])
        min_value = float(clean_series.min())
        max_value = float(clean_series.max())
        mean_value = float(clean_series.mean())
        change = last_value - first_value
        change_rate = change / first_value * 100 if first_value else 0.0
        direction = "上升" if change > 0 else "下降" if change < 0 else "基本持平"
        return [
            f"{column} 从 {first_value:.2f} 变化到 {last_value:.2f}，整体呈{direction}趋势，累计变化 {change:.2f}，变化率约 {change_rate:.2f}%。",
            f"{column} 的区间范围为 {min_value:.2f} 到 {max_value:.2f}，平均值约 {mean_value:.2f}，可作为报告中的核心解释指标。",
        ]

    def _select_target_columns(self, numeric_columns: list[str], query: str) -> list[str]:
        """根据查询选择目标字段。"""
        matched = [column for column in numeric_columns if self._normalize_column(column) in query]
        if matched:
            related = [column for column in numeric_columns if column not in matched and column not in {"年份", "年度"}]
            return (matched + related)[:3]
        filtered = [column for column in numeric_columns if column not in {"年份", "年度"}]
        return (filtered or numeric_columns)[:3]

    def _normalize_column(self, column: str) -> str:
        """去除字段单位便于匹配。"""
        normalized = column.replace("（", "(").replace("）", ")")
        if "(" in normalized:
            normalized = normalized.split("(", maxsplit=1)[0]
        return normalized.strip()

    def _build_system_prompt(self) -> str:
        """构建 Claude API 系统提示词。"""
        return (
            "你是 DataPilot AutoInsight 的中文数据分析规划智能体。"
            "请只返回 JSON，不要返回 Markdown。JSON 字段包括 target_columns、chart_types、analysis_focus、insights。"
            "chart_types 只能从 line、bar、scatter、hist、box、heatmap 中选择。"
            "insights 必须是面向普通用户的中文业务洞察，说明趋势、异常、影响和下一步建议。"
        )

    def _build_payload(self, data_result: dict, query: str, chart_types: list[str] | None) -> dict:
        """构建 Claude API 输入载荷。"""
        summary = data_result.get("summary", {})
        return {
            "query": query,
            "allowed_chart_types": chart_types or list(self.config.default_chart_types),
            "summary": {
                "rows": summary.get("rows", 0),
                "columns": summary.get("columns", 0),
                "column_names": summary.get("column_names", []),
                "dtypes": summary.get("dtypes", {}),
                "missing_values": summary.get("missing_values", {}),
                "numeric_summary": summary.get("numeric_summary", {}),
            },
        }
