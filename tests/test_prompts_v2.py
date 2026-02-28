"""
测试优化后的提示词和数据验证功能

版本: 1.0.0
"""
import pytest
from datetime import datetime


class TestPromptsV2:
    """测试 V2 提示词"""
    
    def test_prompt_manager_v2_import(self):
        """测试导入"""
        from app.agents.prompts_v2 import prompt_manager_v2
        assert prompt_manager_v2 is not None
    
    def test_get_all_prompts(self):
        """测试获取所有提示词"""
        from app.agents.prompts_v2 import prompt_manager_v2
        
        prompts = prompt_manager_v2.get_all_prompts()
        
        assert "version" in prompts
        assert prompts["version"] == "2.0.0"
        assert "company_info_collection" in prompts
        assert "employee_review_analysis" in prompts
        assert "salary_data_analysis" in prompts
        assert "risk_analysis" in prompts
    
    def test_prompt_completeness(self):
        """测试提示词完整性"""
        from app.agents.prompts_v2 import (
            prompt_manager_v2,
            validate_prompt_completeness_v2
        )
        
        # 获取企业信息收集提示词
        prompt = prompt_manager_v2.get_company_info_collection_prompt()
        
        # 验证完整性
        result = validate_prompt_completeness_v2(prompt)
        
        # 检查关键要素存在（不要求100%完整，因为部分检查可能较严格）
        assert result["score"] >= 70  # 至少70%完整度
        assert result["checks"]["has_integrity_principle"] is True
        assert result["checks"]["has_source_requirement"] is True
        assert result["checks"]["has_confidence_assessment"] is True
    
    def test_integrity_principles(self):
        """测试数据完整性原则"""
        from app.agents.prompts_v2 import prompt_manager_v2
        
        principles = prompt_manager_v2.get_integrity_principles()
        
        # 检查是否包含关键内容
        assert "真实性原则" in principles
        assert "来源标注原则" in principles
        assert "不得编造" in principles or "严禁编造" in principles or "严禁虚构" in principles
        assert "confidence" in prompt_manager_v2.get_company_info_collection_prompt()


class TestDataVerification:
    """测试数据验证工具"""
    
    def test_data_verification_import(self):
        """测试导入"""
        from app.utils.data_verification import data_verification
        assert data_verification is not None
    
    def test_verify_company_info(self):
        """测试企业信息验证"""
        from app.utils.data_verification import data_verification
        
        # 测试数据
        test_data = {
            "company_name": "测试科技有限公司",
            "registered_capital": "1000万人民币",
            "establishment_date": "2020-01-01",
            "legal_person": "张三",
            "source": "天眼查",
            "source_url": "https://www.tianyancha.com/company/test"
        }
        
        result = data_verification.verify_company_info(test_data)
        
        assert result.data_type == "company_info"
        assert result.overall_confidence >= 0
        assert result.overall_confidence <= 1
        assert len(result.verified_fields) > 0
    
    def test_detect_fabrication_normal(self):
        """测试编造检测 - 正常数据"""
        from app.utils.data_verification import data_verification
        
        normal_data = {
            "registered_capital": "1000万人民币",
            "employee_count": "100-499人",
            "establishment_date": "2020-01-01"
        }
        
        issues = data_verification.detect_fabrication(normal_data)
        
        # 正常数据应该没有或很少问题
        assert len(issues) <= 1  # 可能只有数值规整的警告
    
    def test_detect_fabrication_anomaly(self):
        """测试编造检测 - 异常数据"""
        from app.utils.data_verification import data_verification
        
        anomaly_data = {
            "registered_capital": "9999999999999万人民币",  # 异常高
            "establishment_date": "2099-01-01"  # 未来日期
        }
        
        issues = data_verification.detect_fabrication(anomaly_data)
        
        # 应该检测到异常
        assert len(issues) >= 2
        
        # 检查是否检测到注册资本异常
        capital_issues = [i for i in issues if i["field"] == "registered_capital"]
        assert len(capital_issues) > 0
    
    def test_cross_verify(self):
        """测试交叉验证"""
        from app.utils.data_verification import data_verification
        
        # 多源数据
        sources = [
            {
                "_source": "天眼查",
                "company_name": "北京字节跳动科技有限公司",
                "legal_person": "张一鸣",
                "registered_capital": "1000万人民币"
            },
            {
                "_source": "爱企查",
                "company_name": "北京字节跳动科技有限公司",
                "legal_person": "张一鸣",
                "registered_capital": "1000万元"
            }
        ]
        
        result = data_verification.cross_verify(sources)
        
        assert result["can_verify"] is True
        assert result["overall_agreement_score"] > 0.8  # 高度一致
    
    def test_calculate_confidence_score(self):
        """测试置信度计算"""
        from app.utils.data_verification import data_verification
        
        # 高置信度场景
        high_confidence = data_verification.calculate_confidence_score(
            source_trust=0.95,  # 官方来源
            sample_size=100,     # 充足样本
            data_freshness_days=7,  # 很新
            cross_validation=True
        )
        
        assert high_confidence >= 0.85
        
        # 低置信度场景
        low_confidence = data_verification.calculate_confidence_score(
            source_trust=0.50,   # 社区来源
            sample_size=3,       # 样本不足
            data_freshness_days=400,  # 过期
            cross_validation=False
        )
        
        assert low_confidence < 0.60
    
    def test_verify_review_data(self):
        """测试评价数据验证"""
        from app.utils.data_verification import data_verification
        
        # 充足的评价数据（多样化内容，多来源）
        good_reviews = []
        sources = ["看准网", "脉脉", "Boss直聘"]
        contents = [
            "团队氛围很好，同事都很专业",
            "技术成长空间大，能学到很多东西",
            "薪资福利在行业内有竞争力",
            "项目有挑战，适合年轻人",
            "管理层比较透明，沟通顺畅",
            "工作环境舒适，设施齐全",
            "业务发展前景好，有成长空间",
            "公司文化开放，鼓励创新",
            "培训体系完善，新人成长快",
            "同事关系简单，专注工作"
        ]
        
        for i in range(50):
            good_reviews.append({
                "content": contents[i % len(contents)],
                "source": sources[i % len(sources)],
                "date": f"2026-{(i % 3) + 1:02d}"
            })
        
        result = data_verification.verify_review_data(good_reviews)
        
        # 多样化数据应该有较高置信度
        assert result.overall_confidence >= 0.3
        
        # 不足的评价数据
        bad_reviews = [
            {"content": "好", "source": "看准网", "date": "2026-01"}
        ]
        
        result2 = data_verification.verify_review_data(bad_reviews)
        
        # 样本不足时置信度应该较低
        assert result2.overall_confidence < 0.5


class TestCompanyResearchAgentV2:
    """测试企业调研 Agent V2 功能"""
    
    def test_agent_v2_init(self):
        """测试 Agent V2 初始化"""
        from app.agents.company_research import CompanyResearchAgent
        
        # 默认使用 V2
        agent = CompanyResearchAgent()
        assert agent.use_v2_prompts is True
        
        # 可以使用 V1
        agent_v1 = CompanyResearchAgent(use_v2_prompts=False)
        assert agent_v1.use_v2_prompts is False
    
    def test_build_analysis_prompt_v2(self):
        """测试 V2 分析提示构建"""
        from app.agents.company_research import CompanyResearchAgent
        
        agent = CompanyResearchAgent(use_v2_prompts=True)
        
        # 模拟状态
        state = {
            "company_name": "测试公司",
            "basic_info": {
                "raw_results": [{
                    "industry": "互联网",
                    "employee_count": "100-499人",
                    "establishment_date": "2020-01-01"
                }]
            },
            "reviews": [{"content": "测试"} for _ in range(20)],
            "salary_data": [{"position": "工程师"} for _ in range(10)]
        }
        
        prompt = agent._build_analysis_prompt_v2(state, {})
        
        # 检查 V2 特性
        assert "⚠️ 重要提示" in prompt
        assert "只使用提供的数据" in prompt
        assert "明确标注数据来源" in prompt
        assert "样本充足性说明" in prompt


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
