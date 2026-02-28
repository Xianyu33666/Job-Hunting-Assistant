"""
代码精简脚本
删除与 MCP 服务重复的原生代码
"""
import os
import re
from pathlib import Path
from typing import List, Set


def find_redundant_search_code(file_path: Path) -> List[dict]:
    """查找冗余的搜索代码"""
    issues = []
    
    content = file_path.read_text(encoding="utf-8")
    
    # 检查是否有重复的多源搜索逻辑（当 MCP 可用时）
    patterns = [
        # 检查是否在 MCP 迁移后仍保留完整的多源搜索
        (r"class.*SearchSource.*BaseCompanySource", "可能冗余的搜索源类"),
        (r"BaiduWebSearchSource|TianyanchaSource|QccSource", "具体搜索源实现（可由 MCP 替代）"),
        (r"search_aggregator.*search_enterprise", "搜索聚合器调用"),
    ]
    
    for pattern, desc in patterns:
        if re.search(pattern, content):
            issues.append({
                "file": str(file_path),
                "pattern": pattern,
                "description": desc,
            })
    
    return issues


def suggest_refactoring(file_path: Path) -> List[str]:
    """建议重构"""
    suggestions = []
    
    content = file_path.read_text(encoding="utf-8")
    
    # 建议 1: 简化搜索服务初始化
    if "search_aggregator" in content and "mcp" not in content.lower():
        suggestions.append(
            f"{file_path}: 考虑使用 mcp_job_tools_v2.search_company() 替代原生搜索"
        )
    
    # 建议 2: 简化文档生成
    if "ReportGenerator" in content and "export_to_pdf" in content:
        suggestions.append(
            f"{file_path}: 考虑使用 mcp_job_tools_v2.generate_report_pdf() 替代原生 PDF 生成"
        )
    
    return suggestions


def generate_refactoring_report(project_root: Path) -> str:
    """生成重构报告"""
    report = ["# 代码精简报告", ""]
    
    all_issues = []
    all_suggestions = []
    
    # 扫描 Python 文件
    for py_file in project_root.rglob("*.py"):
        # 跳过测试文件和迁移脚本
        if "test" in py_file.name or "migrate" in py_file.name:
            continue
        
        issues = find_redundant_search_code(py_file)
        all_issues.extend(issues)
        
        suggestions = suggest_refactoring(py_file)
        all_suggestions.extend(suggestions)
    
    # 生成报告
    report.append("## 发现的潜在冗余代码\n")
    if all_issues:
        for issue in all_issues[:20]:  # 限制显示前 20 个
            report.append(f"- **{issue['file']}**")
            report.append(f"  - 模式: `{issue['pattern']}`")
            report.append(f"  - 描述: {issue['description']}")
            report.append("")
    else:
        report.append("未发现明显的冗余代码。\n")
    
    report.append("\n## 重构建议\n")
    if all_suggestions:
        for suggestion in all_suggestions[:20]:
            report.append(f"- {suggestion}")
    else:
        report.append("暂无重构建议。\n")
    
    report.append("\n## 建议的迁移步骤\n")
    report.append("1. 更新配置，启用 MCP 服务")
    report.append("2. 使用适配器包装原生调用")
    report.append("3. 添加 fallback 机制")
    report.append("4. 测试功能完整性")
    report.append("5. 移除冗余的原生实现")
    
    return "\n".join(report)


def create_simplified_config():
    """创建简化后的配置模板"""
    config = '''"""
简化后的 MCP 配置
移除了与 MCP 重复的原生搜索配置
"""

# 新的配置：使用 MCP 适配器
MCP_SEARCH_CONFIG = {
    "primary": "mcp",  # 优先使用 MCP
    "fallback": "native",  # 失败时回退到原生
    "mcp_backends": ["brave-search", "tavily"],
}

# 文档生成配置
MCP_DOCUMENT_CONFIG = {
    "primary": "mcp-md-pdf",
    "fallback": "native",
}

# 网页抓取配置
MCP_FETCH_CONFIG = {
    "simple_pages": "mcp-fetch",  # 简单页面用 MCP
    "complex_pages": "native",  # 复杂页面用原生 browser_use
}
'''
    return config


if __name__ == "__main__":
    project_root = Path(__file__).parent.parent
    
    print("正在分析项目代码...")
    
    # 生成报告
    report = generate_refactoring_report(project_root)
    
    # 保存报告
    report_path = project_root / "REFACTORING_REPORT.md"
    report_path.write_text(report, encoding="utf-8")
    
    print(f"报告已保存到: {report_path}")
    print("\n" + "=" * 60)
    print(report)
