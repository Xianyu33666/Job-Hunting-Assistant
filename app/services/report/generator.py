"""
报告生成服务
支持多种格式导出：Markdown、PDF、Word、JSON
"""
import json
import os
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

from jinja2 import Template

from app.core.logging import get_logger
from app.models.schemas import RiskItem, RiskSeverity

logger = get_logger(__name__)


# 报告导出目录
REPORTS_DIR = Path(tempfile.gettempdir()) / "job_hunting_reports"
REPORTS_DIR.mkdir(exist_ok=True)


class ReportGenerator:
    """报告生成器"""
    
    def __init__(self):
        self.markdown_template = Template("""
# {{ company_name }} 企业深度调研报告

> **生成时间**：{{ generated_at }}
> **报告版本**：v2.0 详细版
> **数据来源**：{{ data_source_count }} 个网站

---

## 📋 目录

1. [综合评分](#综合评分)
2. [企业概况](#企业概况)
3. [薪资福利分析](#薪资福利分析)
4. [员工评价](#员工评价)
5. [新闻舆情](#新闻舆情)
6. [风险评估](#风险评估)
7. [数据来源明细](#数据来源明细)
8. [综合评价与建议](#综合评价与建议)

---

## 📊 综合评分

**总体评分：{{ overall_score }}/100**

{{ score_comment }}

### 评分维度

| 维度 | 得分 | 说明 |
|------|------|------|
| 企业规模 | {{ score_dimensions.company_size }}/20 | 注册资本和员工规模 |
| 薪资竞争力 | {{ score_dimensions.salary }}/25 | 薪资水平在行业中的位置 |
| 员工满意度 | {{ score_dimensions.satisfaction }}/25 | 基于员工评价 |
| 舆情正面度 | {{ score_dimensions.sentiment }}/15 | 新闻和评价倾向 |
| 风险控制 | {{ score_dimensions.risk }}/15 | 法律诉讼和负面信息 |

---

## 🏢 企业概况

{{ company_summary }}

### 基本信息

| 项目 | 信息 |
|------|------|
| **企业名称** | {{ company_name }} |
{% if industry %}| **所属行业** | {{ industry }}{% endif %}
{% if employee_count %}| **企业规模** | {{ employee_count }}{% endif %}
{% if establishment_date %}| **成立时间** | {{ establishment_date }}{% endif %}
{% if website %}| **官方网站** | [{{ website }}]({{ website }}){% endif %}
{% if registered_capital %}| **注册资本** | {{ registered_capital }}{% endif %}
{% if legal_person %}| **法定代表人** | {{ legal_person }}{% endif %}
{% if address %}| **注册地址** | {{ address }}{% endif %}

---

## 💼 薪资福利分析

{% if salary_data %}
### 薪资水平

{% for item in salary_data[:10] %}
#### {{ loop.index }}. {{ item.position or '未知岗位' }}
- **薪资范围**：{{ item.salary_range or '暂无薪资' }}
{% if item.sample_count %}- **样本数量**：{{ item.sample_count }} 个样本{% endif %}
{% if item.source %}- **数据来源**：{{ item.source }}{% endif %}

{% endfor %}

### 薪资分析

{{ salary_comment }}

### 薪资竞争力评价

{% if salary_competitiveness %}
- **整体竞争力**：{{ salary_competitiveness.overall }}
- **高收入岗位**：{{ salary_competitiveness.high_income_positions }}
- **福利评价**：{{ salary_competitiveness.benefits }}
{% endif %}

{% else %}
暂无薪资数据
{% endif %}

---

## 😊 员工评价

{% if reviews %}
### 综合评价

{% if reviews.average_rating %}- **平均评分**：{{ reviews.average_rating }}/5
{% else %}- **平均评分**：暂无评分数据
{% endif %}
- **评价数量**：{{ reviews.total_reviews }}条
- **数据来源**：{{ reviews_sources }}

### 优点

{{ reviews.pros_summary }}

### 缺点

{{ reviews.cons_summary }}

### 最近评价（按时间排序）

{% if reviews.recent_reviews %}
{% for review in reviews.recent_reviews[:15] %}
#### {{ loop.index }}. {{ review.date or '时间未知' }}

- **来源**：{{ review.source or '未知来源' }}
{% if review.rating %}- **评分**：{{ review.rating }}/5{% endif %}
{% if review.position %}- **职位**：{{ review.position }}{% endif %}
- **内容**：{{ review.content or '无内容' }}

---
{% endfor %}
{% else %}
暂无具体评价内容
{% endif %}
{% else %}
暂无员工评价数据
{% endif %}

---

## 📰 新闻舆情

{% if news %}
### 新闻列表

{% for item in news[:10] %}
#### {{ loop.index }}. {{ item.title }}

- **来源**：{{ item.source }}
- **日期**：{{ item.date }}
{% if item.summary %}
- **摘要**：{{ item.summary[:200] }}{% endif %}
{% if item.url %}
- **链接**：[查看原文]({{ item.url }}){% endif %}

---
{% endfor %}

### 舆情分析

{{ news_sentiment }}
{% else %}
暂无相关新闻
{% endif %}

---

## ⚠️ 风险评估

{% if risks %}
### 风险列表

{% for risk in risks %}
#### {{ loop.index }}. {{ risk.title }}

- **类型**：{{ risk.type }}
- **严重程度**：{{ risk.severity }}
- **描述**：{{ risk.description }}
{% if risk.occurred_at %}- **发生时间**：{{ risk.occurred_at }}{% endif %}
{% if risk.source %}- **信息来源**：{{ risk.source }}{% endif %}

---
{% endfor %}

### 风险总结

- **高风险数量**：{{ risk_summary.high }} 项
- **中风险数量**：{{ risk_summary.medium }} 项
- **低风险数量**：{{ risk_summary.low }} 项

{% if risk_summary.advice %}
### 建议

{{ risk_summary.advice }}
{% endif %}

{% else %}
✅ 未发现明显风险
{% endif %}

---

## 📑 数据来源明细

### 数据概览

本报告基于以下数据源生成：

{% for source, info in data_sources.summary.items() %}
- **{{ source }}**：{{ info }}
{% endfor %}

### 详细来源链接

| 序号 | 类型 | 来源名称 | 链接 |
|------|------|----------|------|
{% for detail in data_sources.details[:30] %}
| {{ loop.index }} | {{ detail.type }} | {{ detail.name }} | [查看]({{ detail.url }}) |
{% endfor %}
{% if data_sources.details|length > 30 %}
*还有 {{ data_sources.details|length - 30 }} 个来源未展示*
{% endif %}

---

## 💡 综合评价与建议

{{ comprehensive_analysis }}

### 适合人群

{{ suitable_for }}

### 注意事项

{{ cautions }}

### 总结

{{ summary }}

---

*本报告仅供参考，数据来源于公开网络信息，请自行判断信息的准确性和时效性。*

**报告生成时间**：{{ generated_at }}
**数据更新时间**：{{ data_update_time }}
""")
    
    def generate(
        self,
        company_name: str,
        research_data: Dict[str, Any],
        analysis: str
    ) -> Dict[str, Any]:
        """
        生成企业调研报告
        
        Args:
            company_name: 企业名称
            research_data: 调研数据
            analysis: LLM分析结果
            
        Returns:
            报告数据
        """
        try:
            # 验证并修复企业名称
            company_name = self._validate_company_name(company_name, research_data, analysis)
            logger.info("generating_report", company=company_name)
            
            # 计算评分
            overall_score = self._calculate_score(research_data)
            
            # 构建报告上下文 - 确保所有值都不是 None
            # 获取评分维度（含详情）
            score_dimensions_result = self._calculate_score_dimensions(research_data, overall_score)

            # 评估数据质量
            data_quality = self._evaluate_data_quality(research_data)

            # 标准化薪资数据（只计算一次）
            normalized_salary = self._normalize_salary_data(research_data.get("salary_data") or [])

            context = {
                "company_name": company_name,
                "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "data_update_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "overall_score": overall_score,
                "score_comment": self._get_score_comment(overall_score),
                "score_dimensions": score_dimensions_result.get("scores", {}),
                "score_dimension_details": score_dimensions_result.get("details", {}),
                "data_quality": data_quality,
                "company_summary": analysis[:800] if analysis else "暂无企业概况信息",
                "industry": research_data.get("industry") or "",
                "employee_count": research_data.get("employee_count") or "",
                "establishment_date": research_data.get("establishment_date") or "",
                "website": research_data.get("website") or "",
                "registered_capital": research_data.get("registered_capital") or "",
                "legal_person": research_data.get("legal_person") or "",
                "address": research_data.get("address") or "",
                # 标准化薪资数据
                "salary_data": normalized_salary,
                "salary_comment": self._analyze_salary(normalized_salary),
                "salary_competitiveness": self._analyze_salary_competitiveness(normalized_salary),
                "reviews": research_data.get("reviews") or {},
                "reviews_sources": self._extract_review_sources(research_data.get("reviews") or {}),
                "news": research_data.get("news") or [],
                "news_sentiment": self._analyze_news_sentiment(research_data.get("news") or []),
                "risks": self._extract_risks(research_data.get("risks") or []),
                "risk_summary": self._summarize_risks(research_data.get("risks") or []),
                "comprehensive_analysis": analysis if analysis else "暂无分析",
                "suitable_for": self._generate_suitable_for(research_data),
                "cautions": self._generate_cautions(research_data.get("risks") or []),
                "summary": self._generate_summary(overall_score, research_data),
                "data_sources": {},
                "data_source_count": 0,
            }

            # 清理并验证数据源信息
            context["data_sources"] = self._build_data_sources(research_data)
            
            # 生成Markdown报告
            markdown_content = self.markdown_template.render(**context)
            
            # 构建完整的data_summary供前端使用
            basic_info = {
                "industry": research_data.get("industry") or "",
                "scale": research_data.get("employee_count") or "",
                "establishment_date": research_data.get("establishment_date") or "",
                "registered_capital": research_data.get("registered_capital") or "",
                "legal_person": research_data.get("legal_person") or "",
                "address": research_data.get("address") or "",
                "status": research_data.get("status") or "",
            }

            # 获取基础信息
            if research_data.get("basic_info") and isinstance(research_data["basic_info"], dict):
                raw_results = research_data["basic_info"].get("raw_results", [])
                if raw_results and isinstance(raw_results[0], dict):
                    basic_info_data = raw_results[0]
                    if not basic_info.get("industry") and basic_info_data.get("industry"):
                        basic_info["industry"] = basic_info_data.get("industry")
                    if not basic_info.get("scale") and basic_info_data.get("employee_count"):
                        basic_info["scale"] = basic_info_data.get("employee_count")
                    if not basic_info.get("establishment_date") and basic_info_data.get("establishment_date"):
                        basic_info["establishment_date"] = basic_info_data.get("establishment_date")
                    if not basic_info.get("registered_capital") and basic_info_data.get("registered_capital"):
                        basic_info["registered_capital"] = basic_info_data.get("registered_capital")
                    if not basic_info.get("legal_person") and basic_info_data.get("legal_person"):
                        basic_info["legal_person"] = basic_info_data.get("legal_person")
                    if not basic_info.get("address") and basic_info_data.get("address"):
                        basic_info["address"] = basic_info_data.get("address")

            # 构建薪资数据
            salary_summary = {
                "average_monthly": 0,
                "range": "",
                "sample_count": len(normalized_salary),
            }
            if normalized_salary:
                salaries = [s.get("monthly_salary", 0) for s in normalized_salary if s.get("monthly_salary")]
                if salaries:
                    salary_summary["average_monthly"] = sum(salaries) / len(salaries)
                    salary_summary["range"] = f"{min(salaries)//1000}k-{max(salaries)//1000}k"

            # 构建评价数据
            reviews_data = research_data.get("reviews") or {}
            reviews_summary = {
                "total_count": reviews_data.get("total_reviews", 0),
                "average_rating": reviews_data.get("average_rating", 0),
                "pros": reviews_data.get("pros", []),
                "cons": reviews_data.get("cons", []),
                "recent_reviews": reviews_data.get("recent_reviews", [])[:5],
            }

            # 构建在招岗位数据
            job_openings = research_data.get("job_openings") or {}
            job_summary = {
                "total_count": job_openings.get("total_count", 0) if isinstance(job_openings, dict) else 0,
            }

            # 构建风险评估数据
            risks_data = research_data.get("risks") or []
            risk_summary = {
                "total_count": len(risks_data),
                "high_risks": len([r for r in risks_data if r.get("severity") in ["high", "critical"]]),
                "items": risks_data[:5],
            }

            # 构建新闻数据
            news_data = research_data.get("news") or []
            news_summary = {
                "total_count": len(news_data),
                "items": news_data[:5],
            }

            # AI总结
            ai_summary = context.get("comprehensive_analysis", "")[:500] if context.get("comprehensive_analysis") else "暂无AI总结"

            report = {
                "company_name": company_name,
                "generated_at": datetime.now().isoformat(),
                "overall_score": overall_score,
                "format": "markdown",
                "content": markdown_content,
                "data_summary": {
                    "salary_count": len(normalized_salary),
                    "salary_data": salary_summary,
                    "review_count": (research_data.get("reviews") or {}).get("total_reviews", 0),
                    "reviews": reviews_summary,
                    "job_openings": job_summary,
                    "risk_assessment": risk_summary,
                    "recent_news": news_summary,
                    "basic_info": basic_info,
                    "ai_summary": ai_summary,
                    "dimension_scores": {
                        "company_stability": score_dimensions_result.get("scores", {}).get("company_stability", 70),
                        "salary_competitiveness": score_dimensions_result.get("scores", {}).get("salary_competitiveness", 70),
                        "work_environment": score_dimensions_result.get("scores", {}).get("work_environment", 70),
                        "career_growth": score_dimensions_result.get("scores", {}).get("career_growth", 70),
                        "work_life_balance": score_dimensions_result.get("scores", {}).get("work_life_balance", 70),
                    },
                    "data_quality": data_quality,
                }
            }
            
            logger.info("report_generated", company=company_name, score=overall_score)
            return report
            
        except Exception as e:
            logger.error("report_generation_failed", company=company_name, error=str(e))
            raise
    
    def _calculate_score(self, data: Dict[str, Any]) -> int:
        """计算综合评分 - 基于真实数据质量"""
        score = 0  # 从0开始，根据实际数据计算

        # 评估数据质量
        data_quality = self._evaluate_data_quality(data)

        # 根据数据质量计算基础分
        quality_score = data_quality['quality_score']  # 0-40分
        score += quality_score

        # 企业规模评分 (最高20分)
        employee_count = data.get("employee_count", "")
        registered_capital = data.get("registered_capital", "")
        if employee_count or registered_capital:
            if "10000" in str(employee_count) or "亿" in str(registered_capital):
                score += 20
            elif "1000" in str(employee_count) or "千万" in str(registered_capital):
                score += 15
            elif "500" in str(employee_count) or "百万" in str(registered_capital):
                score += 10
            else:
                score += 5

        # 薪资竞争力评分 (最高25分)
        salary_data = data.get("salary_data")
        if salary_data and isinstance(salary_data, dict):
            avg_salary = salary_data.get("average_monthly", 0)
            if avg_salary >= 40000:
                score += 25
            elif avg_salary >= 30000:
                score += 20
            elif avg_salary >= 20000:
                score += 15
            elif avg_salary > 0:
                score += 10

        # 员工满意度评分 (最高25分)
        reviews_data = data.get("reviews", {})
        if isinstance(reviews_data, dict):
            rating = reviews_data.get("average_rating")
            total = reviews_data.get("total_count", 0) or reviews_data.get("total_reviews", 0)

            # 确保rating是有效数字
            if rating and isinstance(rating, (int, float)) and rating > 0:
                # 评分得分
                if rating >= 4.5:
                    score += 15
                elif rating >= 4.0:
                    score += 12
                elif rating >= 3.5:
                    score += 8
                elif rating >= 3.0:
                    score += 5

                # 样本量加成
                if total >= 100:
                    score += 10
                elif total >= 50:
                    score += 7
                elif total >= 10:
                    score += 3

        # 舆情正面度评分 (最高15分)
        news = data.get("news") or []
        if news:
            positive_count = sum(1 for n in news if n.get("sentiment") == "positive")
            negative_count = sum(1 for n in news if n.get("sentiment") == "negative")

            if positive_count > negative_count:
                score += 15
            elif positive_count == negative_count:
                score += 8
            else:
                score += 3

        # 风险控制评分 (最高15分)
        risks = data.get("risks") or []
        if not risks:
            score += 15  # 无风险信息，默认满分
        else:
            high_risks = sum(1 for r in risks if r.get("severity") in ["high", "critical"])
            if high_risks == 0:
                score += 10
            elif high_risks <= 2:
                score += 5
            # 高风险太多不加分

        return max(0, min(100, score))

    def _evaluate_data_quality(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """评估数据质量"""
        quality_score = 0
        sources = []
        details = {}

        # 检查企业基本信息
        basic_info = data.get("basic_info") or data.get("company_info") or {}
        if basic_info and isinstance(basic_info, dict):
            if basic_info.get("name") or basic_info.get("company_name"):
                quality_score += 10
                details['has_basic_info'] = True
                sources.append("企业工商信息")

        # 检查薪资数据
        salary_data = data.get("salary_data")
        if salary_data and isinstance(salary_data, dict):
            sample_count = salary_data.get("sample_count", 0)
            if sample_count > 0:
                quality_score += 10
                details['has_salary_data'] = True
                details['salary_sample_count'] = sample_count
                sources.append("招聘平台薪资数据")

        # 检查员工评价
        reviews = data.get("reviews")
        if reviews and isinstance(reviews, dict):
            total = reviews.get("total_count", 0) or reviews.get("total_reviews", 0)
            if total > 0:
                quality_score += 10
                details['has_reviews'] = True
                details['review_count'] = total
                sources.append("员工评价数据")

        # 检查新闻
        news = data.get("news") or []
        if news:
            quality_score += 5
            details['has_news'] = True
            details['news_count'] = len(news)
            sources.append("新闻舆情数据")

        # 检查风险信息
        risks = data.get("risks") or []
        if risks:
            quality_score += 5
            details['has_risks'] = True
            details['risk_count'] = len(risks)

        return {
            'quality_score': quality_score,
            'sources': sources,
            'details': details,
            'is_reliable': quality_score >= 20
        }
    
    def _validate_company_name(self, company_name: str, research_data: Dict[str, Any], analysis: str = "") -> str:
        """验证并修复企业名称"""
        # 如果名称有效，直接返回
        if company_name and company_name.strip() and company_name not in ["未知企业", "未知", "", "None"]:
            return company_name.strip()
        
        # 尝试从research_data中提取
        # 1. 尝试basic_info
        basic_info = research_data.get("basic_info", {})
        if isinstance(basic_info, dict):
            name = basic_info.get("name") or basic_info.get("company_name")
            if name and name not in ["未知企业", "未知", ""]:
                return name
        elif isinstance(basic_info, list) and len(basic_info) > 0:
            # 如果是列表，尝试从第一条记录提取
            first_item = basic_info[0]
            if isinstance(first_item, dict):
                name = first_item.get("name") or first_item.get("company_name")
                if name:
                    return name
        
        # 2. 尝试company_info
        company_info = research_data.get("company_info", {})
        if isinstance(company_info, dict):
            name = company_info.get("name") or company_info.get("company_name")
            if name and name not in ["未知企业", "未知", ""]:
                return name
        
        # 3. 尝试从分析文本中提取企业名称
        if analysis and isinstance(analysis, str):
            import re
            # 匹配常见的企业名称模式
            patterns = [
                r'([^\n]{2,30}?(?:公司|集团|企业))',
                r'调研对象[:：]\s*([^\n]+)',
                r'企业名称[:：]\s*([^\n]+)',
            ]
            for pattern in patterns:
                match = re.search(pattern, analysis)
                if match:
                    name = match.group(1).strip()
                    if len(name) > 2 and len(name) < 50:
                        return name
        
        # 4. 如果都提取不到，返回默认值
        logger.warning("无法提取企业名称，使用默认值")
        return "未命名企业"

    def _build_data_sources(self, research_data: Dict[str, Any]) -> Dict[str, Any]:
        """构建数据源信息，确保格式正确，包含详细来源信息"""
        sources = {
            "summary": {},  # 概览统计
            "details": []   # 详细来源列表
        }

        # 从 basic_info 提取工商信息数据源
        basic_info = research_data.get("basic_info")
        if basic_info:
            if isinstance(basic_info, list) and len(basic_info) > 0:
                # 从列表项中提取来源信息
                source_names = set()
                source_urls = []
                for item in basic_info[:10]:  # 检查前10项
                    if isinstance(item, dict):
                        src = item.get("source") or item.get("source_name")
                        if src:
                            source_names.add(src)
                        url = item.get("url")
                        if url and "http" in str(url):
                            source_urls.append({
                                "name": src or "工商信息",
                                "url": url,
                                "type": "工商信息"
                            })
                
                # 构建来源描述
                source_desc = f"{len(basic_info)}条数据"
                if source_names:
                    source_desc = f"{', '.join(source_names)} {source_desc}"
                
                sources["summary"]["工商信息"] = source_desc
                sources["details"].extend(source_urls)
                
            elif isinstance(basic_info, dict):
                name = basic_info.get("source_name") or basic_info.get("source") or "工商信息"
                count = basic_info.get("count") or basic_info.get("record_count")
                url = basic_info.get("url")
                if url and "http" in str(url):
                    sources["details"].append({
                        "name": name,
                        "url": url,
                        "type": "工商信息"
                    })
                if isinstance(count, int):
                    sources["summary"][name] = f"{count}条数据"
                else:
                    sources["summary"][name] = "已获取"

        # 从 salary_data 提取薪资数据源
        salary_data = research_data.get("salary_data")
        if salary_data:
            if isinstance(salary_data, list) and len(salary_data) > 0:
                salary_sources = set()
                for item in salary_data[:10]:
                    if isinstance(item, dict):
                        src = item.get("source") or item.get("platform")
                        url = item.get("url")
                        if src:
                            salary_sources.add(src)
                        if url and "http" in str(url):
                            sources["details"].append({
                                "name": src or "薪资数据",
                                "url": url,
                                "type": "薪资数据"
                            })
                
                source_str = f"{len(salary_data)}个岗位"
                if salary_sources:
                    source_str = f"{', '.join(salary_sources)} {source_str}"
                sources["summary"]["薪资数据"] = source_str
            else:
                sources["summary"]["薪资数据"] = "已获取"

        # 从 reviews 提取评价数据源
        reviews = research_data.get("reviews")
        if reviews:
            if isinstance(reviews, dict):
                total = reviews.get("total_reviews", 0)
                recent_reviews = reviews.get("recent_reviews", [])
                
                # 从具体评价中提取来源
                review_sources = set()
                for review in recent_reviews[:10]:
                    if isinstance(review, dict):
                        src = review.get("source") or review.get("platform")
                        if src:
                            review_sources.add(src)
                
                if isinstance(total, int):
                    source_str = f"{total}条评价"
                    if review_sources:
                        source_str = f"{', '.join(review_sources)} {source_str}"
                    sources["summary"]["员工评价"] = source_str
                else:
                    sources["summary"]["员工评价"] = "已获取"
            elif isinstance(reviews, list):
                sources["summary"]["员工评价"] = f"{len(reviews)}条评价"

        # 从 news 提取新闻数据源
        news = research_data.get("news")
        if news:
            if isinstance(news, list) and len(news) > 0:
                news_sources = set()
                for item in news[:10]:
                    if isinstance(item, dict):
                        src = item.get("source") or item.get("site")
                        url = item.get("url")
                        if src:
                            news_sources.add(src)
                        if url and "http" in str(url):
                            sources["details"].append({
                                "name": src or "新闻",
                                "url": url,
                                "type": "新闻舆情"
                            })
                
                source_str = f"{len(news)}条新闻"
                if news_sources:
                    source_str = f"{', '.join(news_sources)} {source_str}"
                sources["summary"]["新闻舆情"] = source_str
            else:
                sources["summary"]["新闻舆情"] = "已获取"

        # 从 risks 提取风险数据源
        risks = research_data.get("risks")
        if risks:
            if isinstance(risks, list) and len(risks) > 0:
                sources["summary"]["风险信息"] = f"{len(risks)}条风险"
            else:
                sources["summary"]["风险信息"] = "已获取"

        # 处理原始的 data_sources 字段中的 URL 信息
        raw_sources = research_data.get("data_sources")
        data_category_keys = {"basic_info", "salary_data", "reviews", "news", "risks", "company_info"}
        
        if raw_sources:
            if isinstance(raw_sources, dict):
                for key, value in raw_sources.items():
                    if key.lower() in data_category_keys:
                        continue
                    if isinstance(value, str) and "http" in value:
                        sources["details"].append({
                            "name": key,
                            "url": value,
                            "type": "其他"
                        })
                    elif isinstance(value, dict):
                        url = value.get("url")
                        count = value.get("count")
                        if url and "http" in url:
                            sources["details"].append({
                                "name": key,
                                "url": url,
                                "type": "其他"
                            })
                        if isinstance(count, int):
                            sources["summary"][key] = f"{count}条"

        return sources

    def _normalize_salary_data(self, salary_data: Any) -> List[Dict[str, Any]]:
        """标准化薪资数据，确保格式正确"""
        if not salary_data:
            return []

        import re

        # 薪资范围匹配模式
        salary_patterns = [
            r'\d+[kK]-?\d+[kK]',  # 10k-20k
            r'\d+[K千]-?\d+[K千]',  # 10K-20K 或 10千-20千
            r'\d+\s*万/?年',  # 30万/年
            r'\d+\s*万/?月',  # 2万/月
            r'¥?\d+,?\d+\s*元/?月',  # 10,000元/月
            r'\$\d+,?\d+\s*k?',  # $10k
            r'月薪\s*\d+',  # 月薪10000
            r'年薪\s*\d+',  # 年薪30万
            r'\d+-\d+\s*元',  # 10000-20000元
        ]

        def has_salary_info(text: str) -> bool:
            """检查文本中是否包含薪资信息"""
            if not text:
                return False
            for pattern in salary_patterns:
                if re.search(pattern, text, re.IGNORECASE):
                    return True
            return False

        def extract_salary(text: str) -> str:
            """从文本中提取薪资信息"""
            if not text:
                return ""
            for pattern in salary_patterns:
                match = re.search(pattern, text, re.IGNORECASE)
                if match:
                    return match.group(0)
            return ""

        normalized = []
        has_real_salary = False

        for item in salary_data:
            if isinstance(item, dict):
                # 提取各种可能的字段
                position = item.get("position") or item.get("job") or item.get("title") or ""
                salary_range = item.get("salary_range") or item.get("salary") or item.get("avg_salary") or ""
                snippet = item.get("snippet") or item.get("content") or item.get("description") or ""
                sample_count = item.get("sample_count") or item.get("count") or 0

                # 如果salary_range为空或为默认值"暂无"，尝试从snippet中提取
                if not salary_range or salary_range == "暂无":
                    extracted = extract_salary(snippet)
                    if extracted:
                        salary_range = extracted
                        has_real_salary = True
                    # 检查title或snippet是否包含薪资信息
                    elif has_salary_info(position) or has_salary_info(snippet):
                        # 从标题或摘要中提取薪资
                        extracted = extract_salary(position) or extract_salary(snippet)
                        if extracted:
                            salary_range = extracted
                            has_real_salary = True

                # 只有有实际职位名称和薪资数据时才添加
                if position and salary_range and salary_range != "暂无":
                    normalized.append({
                        "position": position,
                        "salary_range": salary_range,
                        "sample_count": sample_count,
                        "source": item.get("source") or item.get("source_platform") or ""
                    })
                    has_real_salary = True
                elif position and not salary_range:
                    # 没有薪资数据的职位也保留，但标记为暂无
                    normalized.append({
                        "position": position,
                        "salary_range": "暂无",
                        "sample_count": sample_count,
                        "source": item.get("source") or item.get("source_platform") or ""
                    })

        # 如果没有任何真实薪资数据，返回空列表让模板显示"暂无薪资数据"
        if not has_real_salary:
            return []

        return normalized
    
    def _get_score_comment(self, score: int) -> str:
        """根据评分生成评语"""
        if score >= 90:
            return "🌟 非常优秀的企业，强烈推荐"
        elif score >= 80:
            return "✅ 优秀的企业，值得考虑"
        elif score >= 70:
            return "👍 不错的企业，可以作为选择"
        elif score >= 60:
            return "⚠️ 一般水平，建议谨慎考虑"
        else:
            return "❌ 存在较多问题，不建议选择"
    
    def _calculate_score_dimensions(self, data: Dict[str, Any], overall_score: int) -> Dict[str, int]:
        """计算各评分维度得分 - 带数据质量标记"""
        dimensions = {
            "company_size": 0,
            "salary": 0,
            "satisfaction": 0,
            "sentiment": 0,
            "risk": 0
        }
        dimension_details = {
            "company_size": "数据不足",
            "salary": "数据不足",
            "satisfaction": "数据不足",
            "sentiment": "数据不足",
            "risk": "数据不足"
        }

        # 企业规模评分 (最高20分)
        employee_count = data.get("employee_count", "")
        registered_capital = data.get("registered_capital", "")
        if employee_count or registered_capital:
            if "10000" in str(employee_count) or "亿" in str(registered_capital):
                dimensions["company_size"] = 20
                dimension_details["company_size"] = "大型企业"
            elif "1000" in str(employee_count) or "千万" in str(registered_capital):
                dimensions["company_size"] = 15
                dimension_details["company_size"] = "中型企业"
            elif "500" in str(employee_count):
                dimensions["company_size"] = 10
                dimension_details["company_size"] = "小型企业"
            else:
                dimensions["company_size"] = 5
                dimension_details["company_size"] = "初创企业"

        # 薪资竞争力评分 (最高25分)
        salary_data = data.get("salary_data")
        if salary_data and isinstance(salary_data, dict):
            avg_salary = salary_data.get("average_monthly", 0)
            sample_count = salary_data.get("sample_count", 0)
            if avg_salary >= 40000:
                dimensions["salary"] = 25
                dimension_details["salary"] = f"平均{avg_salary/1000:.0f}k/月，{sample_count}份样本"
            elif avg_salary >= 30000:
                dimensions["salary"] = 20
                dimension_details["salary"] = f"平均{avg_salary/1000:.0f}k/月，{sample_count}份样本"
            elif avg_salary >= 20000:
                dimensions["salary"] = 15
                dimension_details["salary"] = f"平均{avg_salary/1000:.0f}k/月，{sample_count}份样本"
            elif avg_salary > 0:
                dimensions["salary"] = 10
                dimension_details["salary"] = f"平均{avg_salary/1000:.0f}k/月，{sample_count}份样本"

        # 员工满意度评分 (最高25分)
        # 评分标准：评分等级(最高15分) + 样本量加成(最高10分)
        reviews = data.get("reviews") or {}
        if isinstance(reviews, dict):
            rating = reviews.get("average_rating", 0)
            total = reviews.get("total_count", 0) or reviews.get("total_reviews", 0)

            # 只有当有真实评分时才计算满意度
            if rating and rating > 0:
                # 评分得分 (最高15分)
                if rating >= 4.5:
                    score = 15
                elif rating >= 4.0:
                    score = 12
                elif rating >= 3.5:
                    score = 8
                elif rating >= 3.0:
                    score = 5
                else:
                    score = 0

                # 样本量加成 (最高10分)
                if total >= 100:
                    score += 10
                elif total >= 50:
                    score += 7
                elif total >= 10:
                    score += 3
                else:
                    # 样本量太少，扣分
                    score = 0

                dimensions["satisfaction"] = score
                dimension_details["satisfaction"] = f"评分{rating}分，{total}条评价"
            else:
                # 没有真实评分数据，得0分
                dimensions["satisfaction"] = 0
                dimension_details["satisfaction"] = "无真实员工评价数据"

        # 舆情正面度评分 (最高15分)
        news = data.get("news") or []
        if news:
            positive_count = sum(1 for n in news if n.get("sentiment") == "positive")
            negative_count = sum(1 for n in news if n.get("sentiment") == "negative")

            if positive_count > negative_count:
                dimensions["sentiment"] = 15
                dimension_details["sentiment"] = f"正面{positive_count}篇，负面{negative_count}篇"
            elif positive_count == negative_count:
                dimensions["sentiment"] = 8
                dimension_details["sentiment"] = f"正面{positive_count}篇，负面{negative_count}篇"
            else:
                dimensions["sentiment"] = 3
                dimension_details["sentiment"] = f"正面{positive_count}篇，负面{negative_count}篇"

        # 风险控制评分 (最高15分)
        risks = data.get("risks") or []
        if not risks:
            dimensions["risk"] = 15
            dimension_details["risk"] = "未发现风险"
        else:
            high_risks = sum(1 for r in risks if r.get("severity") in ["high", "critical"])
            if high_risks == 0:
                dimensions["risk"] = 10
                dimension_details["risk"] = f"{len(risks)}项风险，均为中等以下"
            elif high_risks <= 2:
                dimensions["risk"] = 5
                dimension_details["risk"] = f"{high_risks}项高风险"
            else:
                dimensions["risk"] = 0
                dimension_details["risk"] = f"{high_risks}项高风险，建议谨慎"

        # 返回带详情的维度评分
        return {
            "scores": dimensions,
            "details": dimension_details
        }
    
    def _analyze_salary_competitiveness(self, salary_data: List[Dict]) -> Optional[Dict[str, str]]:
        """分析薪资竞争力"""
        if not salary_data:
            return None
        
        overall = "中等"
        high_income = "暂无数据"
        benefits = "暂无数据"
        
        # 分析薪资范围
        salary_ranges = []
        for item in salary_data[:10]:
            if isinstance(item, dict):
                salary = item.get("salary_range") or item.get("salary") or ""
                if salary:
                    salary_ranges.append(salary)
        
        if salary_ranges:
            # 简单判断薪资水平
            high_salary_count = sum(1 for s in salary_ranges if "30万" in s or "40万" in s or "50万" in s)
            if high_salary_count >= 3:
                overall = "较高"
                high_income = "存在高薪岗位"
            elif high_salary_count >= 1:
                overall = "中等偏上"
                high_income = "部分岗位薪资不错"
        
        return {
            "overall": overall,
            "high_income_positions": high_income,
            "benefits": benefits
        }
    
    def _extract_review_sources(self, reviews: Dict[str, Any]) -> str:
        """提取评价来源"""
        if not reviews:
            return "暂无"
        
        sources = set()
        
        if isinstance(reviews, dict):
            recent = reviews.get("recent_reviews") or []
            for review in recent:
                if isinstance(review, dict):
                    src = review.get("source") or review.get("platform")
                    if src:
                        sources.add(src)
        
        if sources:
            return ", ".join(sources)
        return "暂无"
    
    def _analyze_news_sentiment(self, news: List[Dict]) -> str:
        """分析新闻舆情"""
        if not news:
            return "暂无新闻数据"
        
        positive_keywords = ["融资", "上市", "获奖", "增长", "突破", "创新", "合作", "扩张"]
        negative_keywords = ["亏损", "裁员", "投诉", "违法", "处罚", "破产", "欠薪", "欺诈"]
        
        positive_count = 0
        negative_count = 0
        
        for item in news[:20]:
            if isinstance(item, dict):
                title = item.get("title", "")
                summary = item.get("summary", "")
                content = title + summary
                
                for kw in positive_keywords:
                    if kw in content:
                        positive_count += 1
                        break
                
                for kw in negative_keywords:
                    if kw in content:
                        negative_count += 1
                        break
        
        total = len(news)
        
        if negative_count > positive_count + 2:
            return f"舆情偏负面（{positive_count}条正面，{negative_count}条负面），建议关注"
        elif positive_count > negative_count + 3:
            return f"舆情正面（{positive_count}条正面，{negative_count}条负面），企业发展良好"
        else:
            return f"舆情中性（{positive_count}条正面，{negative_count}条负面），需结合具体内容判断"
    
    def _extract_risks(self, risks: List[Dict]) -> List[Dict[str, Any]]:
        """提取风险信息"""
        if not risks:
            return []
        
        extracted = []
        for risk in risks[:10]:  # 最多提取10条
            extracted.append({
                "type": risk.get("source", risk.get("type", "unknown")),
                "severity": risk.get("severity", "low"),
                "title": risk.get("title", "")[:100],
                "description": risk.get("description", risk.get("content", ""))[:300]
            })
        return extracted


    def _summarize_risks(self, risks: List[Dict]) -> Dict[str, Any]:
        """总结风险信息"""
        if not risks:
            return {
                "high": 0,
                "medium": 0,
                "low": 0,
                "advice": "未发现明显风险"
            }
        
        high = sum(1 for r in risks if r.get("severity") in ["high", "critical"])
        medium = sum(1 for r in risks if r.get("severity") == "medium")
        low = sum(1 for r in risks if r.get("severity") in ["low", "info"] or not r.get("severity"))
        
        advice = ""
        if high > 0:
            advice = "存在较高风险，建议谨慎考虑入职"
        elif medium > 0:
            advice = "存在一定风险，建议详细了解具体情况"
        else:
            advice = "风险程度较低"
        
        return {
            "high": high,
            "medium": medium,
            "low": low,
            "advice": advice
        }
    
    def _generate_summary(self, score: int, data: Dict[str, Any]) -> str:
        """生成总结"""
        if score >= 80:
            summary = "该企业整体表现优秀，是值得考虑的工作选择。"
        elif score >= 60:
            summary = "该企业整体表现一般，建议深入了解具体情况后再做决定。"
        else:
            summary = "该企业存在较多问题，选择时需格外谨慎。"
        
        # 添加数据完整度说明
        salary_count = len(data.get("salary_data") or [])
        review_count = (data.get("reviews") or {}).get("total_reviews", 0)
        news_count = len(data.get("news") or [])
        
        data_status = []
        if salary_count > 0:
            data_status.append(f"薪资数据{salary_count}条")
        if review_count > 0:
            data_status.append(f"员工评价{review_count}条")
        if news_count > 0:
            data_status.append(f"新闻{news_count}条")
        
        if data_status:
            summary += f"\n\n本次调研收集到{', '.join(data_status)}，数据较为完整。"
        
        return summary
    
    def _analyze_salary(self, salary_data: List[Dict]) -> str:
        """分析薪资水平"""
        if not salary_data:
            return "暂无薪资数据"
        
        # 简化分析逻辑
        return f"共有{len(salary_data)}个岗位的薪资数据"
    
    def _generate_suitable_for(self, data: Dict[str, Any]) -> str:
        """生成适合人群建议"""
        suggestions = []
        
        # 根据企业特点生成建议
        employee_count = data.get("employee_count", "")
        if "大型" in employee_count or "10000" in employee_count:
            suggestions.append("适合追求稳定发展、喜欢大平台的人群")
        elif "中型" in employee_count or "1000" in employee_count:
            suggestions.append("适合希望有成长空间、能接受一定挑战的人群")
        else:
            suggestions.append("适合喜欢创业氛围、能接受不确定性的人群")
        
        reviews = data.get("reviews") or {}
        if reviews.get("average_rating", 0) >= 4.0:
            suggestions.append("员工满意度较高，适合注重工作体验的人群")
        
        return "\n".join([f"- {s}" for s in suggestions]) if suggestions else "请根据个人情况判断"
    
    def _generate_cautions(self, risks: List[Dict]) -> str:
        """生成注意事项"""
        if not risks:
            return "- 未发现明显风险，但仍建议入职前详细了解"
        
        cautions = []
        high_severity = [r for r in risks if r.get("severity") in ["high", "critical"]]
        
        if high_severity:
            cautions.append(f"⚠️ 发现{len(high_severity)}个高风险项，请务必关注")
        
        labor_risks = [r for r in risks if r.get("type") == "labor"]
        if labor_risks:
            cautions.append(f"⚠️ 存在{len(labor_risks)}个劳务相关风险，建议详细了解劳动仲裁情况")
        
        if not cautions:
            cautions.append("- 风险程度较低，但仍建议保持关注")
        
        return "\n".join([f"- {c}" for c in cautions])
    
    def export_to_pdf(
        self,
        report: Dict[str, Any],
        output_path: Optional[Union[str, Path]] = None
    ) -> Dict[str, Any]:
        """
        将报告导出为PDF格式
        
        Args:
            report: 报告数据
            output_path: 输出路径，如不指定则自动生成
            
        Returns:
            导出结果
        """
        try:
            # 尝试使用MarkItDown的PDF导出功能
            from app.integrations.markitdown.converter import markitdown_integration
            
            if output_path is None:
                report_id = report.get("generated_at", datetime.now().isoformat()).replace(":", "-")
                company_name = report.get("company_name", "unknown")
                output_path = REPORTS_DIR / f"{company_name}_{report_id}.pdf"
            else:
                output_path = Path(output_path)
            
            # 获取Markdown内容
            markdown_content = report.get("content", "")
            if not markdown_content:
                return {
                    "success": False,
                    "error": "报告内容为空",
                    "file_path": None
                }
            
            # 使用MarkItDown转换为PDF
            if markitdown_integration.is_available:
                result = markitdown_integration.convert_to_pdf(
                    markdown_content=markdown_content,
                    output_path=output_path
                )
                
                if result.get("success"):
                    logger.info(
                        "pdf_export_success",
                        file=str(output_path),
                        company=report.get("company_name")
                    )
                    return {
                        "success": True,
                        "error": None,
                        "file_path": str(output_path),
                        "file_name": output_path.name,
                        "format": "pdf"
                    }
                else:
                    raise Exception(result.get("error", "PDF生成失败"))
            else:
                # 备用方案：生成HTML后转换
                return self._export_to_pdf_fallback(report, output_path)
                
        except Exception as e:
            logger.error(
                "pdf_export_failed",
                company=report.get("company_name"),
                error=str(e)
            )
            return {
                "success": False,
                "error": f"PDF导出失败: {str(e)}",
                "file_path": None
            }
    
    def _export_to_pdf_fallback(
        self,
        report: Dict[str, Any],
        output_path: Path
    ) -> Dict[str, Any]:
        """PDF导出备用方案"""
        try:
            # 使用reportlab生成简单PDF
            from reportlab.lib.pagesizes import A4
            from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
            from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
            from reportlab.lib.units import inch
            
            doc = SimpleDocTemplate(
                str(output_path),
                pagesize=A4,
                rightMargin=72,
                leftMargin=72,
                topMargin=72,
                bottomMargin=18
            )
            
            # 准备内容
            story = []
            styles = getSampleStyleSheet()
            
            # 标题
            title_style = ParagraphStyle(
                'CustomTitle',
                parent=styles['Heading1'],
                fontSize=24,
                spaceAfter=30
            )
            story.append(Paragraph(
                f"{report.get('company_name', '企业')}调研报告",
                title_style
            ))
            story.append(Spacer(1, 0.2*inch))
            
            # 基本信息
            story.append(Paragraph(
                f"综合评分: {report.get('overall_score', 0)}/100",
                styles['Heading2']
            ))
            story.append(Spacer(1, 0.1*inch))
            
            # 内容（简化版）
            content = report.get("content", "")[:2000]  # 限制长度
            story.append(Paragraph(content, styles['Normal']))
            
            # 生成PDF
            doc.build(story)
            
            logger.info(
                "pdf_export_fallback_success",
                file=str(output_path),
                company=report.get("company_name")
            )
            
            return {
                "success": True,
                "error": None,
                "file_path": str(output_path),
                "file_name": output_path.name,
                "format": "pdf",
                "note": "使用备用方案生成"
            }
            
        except ImportError:
            return {
                "success": False,
                "error": "未安装PDF生成库，请安装 reportlab 或 weasyprint",
                "file_path": None
            }
        except Exception as e:
            logger.error("pdf_fallback_failed", error=str(e))
            return {
                "success": False,
                "error": f"PDF生成失败: {str(e)}",
                "file_path": None
            }
    
    def export_to_word(
        self,
        report: Dict[str, Any],
        output_path: Optional[Union[str, Path]] = None
    ) -> Dict[str, Any]:
        """
        将报告导出为Word格式
        
        Args:
            report: 报告数据
            output_path: 输出路径
            
        Returns:
            导出结果
        """
        try:
            from docx import Document
            from docx.shared import Inches, Pt
            from docx.enum.text import WD_ALIGN_PARAGRAPH
            
            if output_path is None:
                report_id = report.get("generated_at", datetime.now().isoformat()).replace(":", "-")
                company_name = report.get("company_name", "unknown")
                output_path = REPORTS_DIR / f"{company_name}_{report_id}.docx"
            else:
                output_path = Path(output_path)
            
            # 创建Word文档
            doc = Document()
            
            # 添加标题
            title = doc.add_heading(
                f"{report.get('company_name', '企业')}调研报告",
                0
            )
            title.alignment = WD_ALIGN_PARAGRAPH.CENTER
            
            # 添加基本信息
            doc.add_heading("综合评分", level=1)
            score_para = doc.add_paragraph()
            score_para.add_run(f"{report.get('overall_score', 0)}/100").bold = True
            
            # 添加数据摘要
            doc.add_heading("数据摘要", level=1)
            data_summary = report.get("data_summary", {})
            summary_para = doc.add_paragraph()
            summary_para.add_run(f"薪资数据: {data_summary.get('salary_count', 0)}条\n")
            summary_para.add_run(f"员工评价: {data_summary.get('review_count', 0)}条\n")
            summary_para.add_run(f"新闻舆情: {data_summary.get('news_count', 0)}条\n")
            summary_para.add_run(f"风险信息: {data_summary.get('risk_count', 0)}条")
            
            # 添加详细内容
            doc.add_heading("详细内容", level=1)
            content = report.get("content", "")
            
            # 简单分段处理
            paragraphs = content.split("\n\n")
            for para_text in paragraphs[:50]:  # 限制段落数
                if para_text.strip():
                    if para_text.startswith("# "):
                        doc.add_heading(para_text.replace("# ", ""), level=1)
                    elif para_text.startswith("## "):
                        doc.add_heading(para_text.replace("## ", ""), level=2)
                    elif para_text.startswith("### "):
                        doc.add_heading(para_text.replace("### ", ""), level=3)
                    else:
                        doc.add_paragraph(para_text)
            
            # 添加页脚
            doc.add_paragraph()
            footer = doc.add_paragraph()
            footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
            footer_run = footer.add_run(
                f"\n生成时间: {report.get('generated_at', datetime.now().isoformat())}\n"
                "本报告仅供参考，数据来源于公开网络信息"
            )
            footer_run.font.size = Pt(9)
            footer_run.font.color.rgb = None  # 灰色
            
            # 保存文档
            doc.save(str(output_path))
            
            logger.info(
                "word_export_success",
                file=str(output_path),
                company=report.get("company_name")
            )
            
            return {
                "success": True,
                "error": None,
                "file_path": str(output_path),
                "file_name": output_path.name,
                "format": "word"
            }
            
        except ImportError:
            return {
                "success": False,
                "error": "未安装python-docx库，请运行: pip install python-docx",
                "file_path": None
            }
        except Exception as e:
            logger.error(
                "word_export_failed",
                company=report.get("company_name"),
                error=str(e)
            )
            return {
                "success": False,
                "error": f"Word导出失败: {str(e)}",
                "file_path": None
            }
    
    def export_to_markdown(
        self,
        report: Dict[str, Any],
        output_path: Optional[Union[str, Path]] = None
    ) -> Dict[str, Any]:
        """
        将报告导出为Markdown文件
        
        Args:
            report: 报告数据
            output_path: 输出路径
            
        Returns:
            导出结果
        """
        try:
            if output_path is None:
                report_id = report.get("generated_at", datetime.now().isoformat()).replace(":", "-")
                company_name = report.get("company_name", "unknown")
                output_path = REPORTS_DIR / f"{company_name}_{report_id}.md"
            else:
                output_path = Path(output_path)
            
            # 获取Markdown内容
            content = report.get("content", "")
            if not content:
                return {
                    "success": False,
                    "error": "报告内容为空",
                    "file_path": None
                }
            
            # 写入文件
            with open(output_path, "w", encoding="utf-8") as f:
                f.write(content)
            
            logger.info(
                "markdown_export_success",
                file=str(output_path),
                company=report.get("company_name")
            )
            
            return {
                "success": True,
                "error": None,
                "file_path": str(output_path),
                "file_name": output_path.name,
                "format": "markdown",
                "content": content
            }
            
        except Exception as e:
            logger.error(
                "markdown_export_failed",
                company=report.get("company_name"),
                error=str(e)
            )
            return {
                "success": False,
                "error": f"Markdown导出失败: {str(e)}",
                "file_path": None
            }
    
    def export_to_json(
        self,
        report: Dict[str, Any],
        output_path: Optional[Union[str, Path]] = None
    ) -> Dict[str, Any]:
        """
        将报告导出为JSON格式
        
        Args:
            report: 报告数据
            output_path: 输出路径
            
        Returns:
            导出结果
        """
        try:
            if output_path is None:
                report_id = report.get("generated_at", datetime.now().isoformat()).replace(":", "-")
                company_name = report.get("company_name", "unknown")
                output_path = REPORTS_DIR / f"{company_name}_{report_id}.json"
            else:
                output_path = Path(output_path)
            
            # 准备JSON数据
            json_data = {
                "company_name": report.get("company_name"),
                "generated_at": report.get("generated_at"),
                "overall_score": report.get("overall_score"),
                "data_summary": report.get("data_summary"),
                "content": report.get("content"),
                "format": report.get("format")
            }
            
            # 写入文件
            with open(output_path, "w", encoding="utf-8") as f:
                json.dump(json_data, f, ensure_ascii=False, indent=2)
            
            logger.info(
                "json_export_success",
                file=str(output_path),
                company=report.get("company_name")
            )
            
            return {
                "success": True,
                "error": None,
                "file_path": str(output_path),
                "file_name": output_path.name,
                "format": "json",
                "data": json_data
            }
            
        except Exception as e:
            logger.error(
                "json_export_failed",
                company=report.get("company_name"),
                error=str(e)
            )
            return {
                "success": False,
                "error": f"JSON导出失败: {str(e)}",
                "file_path": None
            }
    
    def export_report(
        self,
        report: Dict[str, Any],
        format: str = "markdown",
        output_path: Optional[Union[str, Path]] = None
    ) -> Dict[str, Any]:
        """
        导出报告到指定格式
        
        Args:
            report: 报告数据
            format: 导出格式 (pdf, word, markdown, json)
            output_path: 输出路径
            
        Returns:
            导出结果
        """
        format = format.lower()
        
        if format == "pdf":
            return self.export_to_pdf(report, output_path)
        elif format in ["word", "docx", "doc"]:
            return self.export_to_word(report, output_path)
        elif format in ["markdown", "md"]:
            return self.export_to_markdown(report, output_path)
        elif format == "json":
            return self.export_to_json(report, output_path)
        else:
            return {
                "success": False,
                "error": f"不支持的格式: {format}。支持的格式: pdf, word, markdown, json",
                "file_path": None
            }
    
    def get_report_file(self, file_path: Union[str, Path]) -> Optional[bytes]:
        """
        读取报告文件内容
        
        Args:
            file_path: 文件路径
            
        Returns:
            文件内容(bytes)
        """
        try:
            file_path = Path(file_path)
            if not file_path.exists():
                return None
            
            with open(file_path, "rb") as f:
                return f.read()
                
        except Exception as e:
            logger.error("read_report_file_failed", file=str(file_path), error=str(e))
            return None
    
    def get_supported_formats(self) -> List[Dict[str, str]]:
        """获取支持的导出格式"""
        formats = [
            {
                "format": "markdown",
                "extension": ".md",
                "name": "Markdown",
                "description": "Markdown格式，适合阅读和编辑"
            },
            {
                "format": "json",
                "extension": ".json",
                "name": "JSON",
                "description": "JSON格式，包含完整结构化数据"
            }
        ]
        
        # 检查可选依赖
        try:
            from docx import Document
            formats.append({
                "format": "word",
                "extension": ".docx",
                "name": "Word文档",
                "description": "Microsoft Word格式，适合打印和分享"
            })
        except ImportError:
            pass
        
        try:
            from weasyprint import HTML
            formats.append({
                "format": "pdf",
                "extension": ".pdf",
                "name": "PDF",
                "description": "PDF格式，适合正式场合使用"
            })
        except ImportError:
            try:
                from reportlab.pdfgen import canvas
                formats.append({
                    "format": "pdf",
                    "extension": ".pdf",
                    "name": "PDF (备用)",
                    "description": "PDF格式（使用备用方案）"
                })
            except ImportError:
                pass
        
        return formats


# 全局报告生成器实例
report_generator = ReportGenerator()
