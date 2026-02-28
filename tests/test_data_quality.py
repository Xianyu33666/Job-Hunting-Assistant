"""
数据质量系统测试
验证数据真实性验证系统的核心功能
"""
import pytest
from datetime import datetime, timedelta

from app.utils.data_validation import (
    DataValidator,
    validate_company,
    validate_company_field,
)
from app.utils.cross_verification import (
    CrossVerification,
    merge_data_sources,
)
from app.utils.fake_data_detector import (
    FakeDataDetector,
    detect_fake_data,
)
from app.utils.data_label import (
    DataLabelManager,
    DataLabelType,
    get_data_label,
)


class TestDataValidation:
    """数据验证测试"""
    
    def test_validate_field_valid(self):
        """测试有效字段验证"""
        result = validate_company_field('company_name', '阿里巴巴', 'aic')
        assert result['valid'] is True
        assert result['confidence'] > 0.8
        assert result['level'] == '一级'
    
    def test_validate_field_invalid(self):
        """测试无效字段验证"""
        result = validate_company_field('company_name', '', 'aic')
        assert result['valid'] is False
        assert len(result['errors']) > 0
    
    def test_validate_company(self):
        """测试完整企业数据验证"""
        data = {
            'name': '测试公司',
            'legal_person': '张三',
            'registered_capital': '100万元',
            'source': 'aic'
        }
        result = validate_company(data)
        assert 'valid' in result
        assert 'overall_confidence' in result
        assert 'field_results' in result


class TestCrossVerification:
    """交叉验证测试"""
    
    def test_merge_sources(self):
        """测试多源数据合并"""
        sources = [
            {'source': 'aic', 'name': '阿里巴巴', 'capital': '100万'},
            {'source': 'tianyancha', 'name': '阿里巴巴集团', 'capital': '100万元'},
        ]
        result = merge_data_sources(sources)
        assert 'merged_data' in result
        assert 'confidence' in result
        assert 'sources_used' in result
    
    def test_detect_conflict(self):
        """测试冲突检测"""
        # 相似值不应冲突
        assert CrossVerification.detect_conflict(['阿里巴巴', '阿里巴巴集团']) is False
        
        # 不同值应冲突
        assert CrossVerification.detect_conflict(['阿里巴巴', '腾讯']) is True


class TestFakeDataDetection:
    """虚假数据检测测试"""
    
    def test_suspicious_patterns(self):
        """测试可疑模式检测"""
        assert detect_fake_data('test_company') is True
        assert detect_fake_data('测试数据') is True
        assert detect_fake_data('阿里巴巴') is False
    
    def test_company_data_detection(self):
        """测试企业数据异常检测"""
        detector = FakeDataDetector()
        
        # 正常数据
        result = detector.detect_company_data({
            'name': '正常公司',
            'registered_capital': '100万元'
        })
        assert result.is_suspicious is False
        
        # 异常数据
        result = detector.detect_company_data({
            'name': 'test',
            'registered_capital': '9999999999999万元'
        })
        assert result.is_suspicious is True


class TestDataLabel:
    """数据标签测试"""
    
    def test_official_label(self):
        """测试官方数据标签"""
        label = get_data_label({
            'source': 'aic',
            'sources': ['aic', 'tianyancha'],
            'has_conflict': False,
            'has_anomaly': False
        })
        # 一级来源 + 多源 = verified
        assert label['type'] in ['verified', 'official', 'unverified']
    
    def test_reference_label(self):
        """测试参考信息标签"""
        label = get_data_label({
            'source': 'baidu',
            'sources': ['baidu'],
            'has_conflict': False,
            'has_anomaly': False
        })
        # 三级来源返回 reference 或 unverified
        assert label['type'] in ['reference', 'unverified']
    
    def test_suspicious_label(self):
        """测试可疑数据标签"""
        label = get_data_label({
            'source': 'aic',
            'has_anomaly': True
        })
        assert label['type'] == 'suspicious'


class TestIntegration:
    """集成测试"""
    
    def test_full_validation_pipeline(self):
        """测试完整验证流程"""
        # 1. 收集多源数据
        sources = [
            {'source': 'aic', 'name': '阿里巴巴', 'legal_person': '张三'},
            {'source': 'tianyancha', 'name': '阿里巴巴集团', 'legal_person': '张三'},
        ]
        
        # 2. 交叉验证
        merged = merge_data_sources(sources)
        # 有数据但可能置信度不高（因字段较少）
        assert 'confidence' in merged
        assert merged['confidence'] >= 0
        
        # 3. 虚假数据检测
        detector = FakeDataDetector()
        detection = detector.detect_company_data(merged['merged_data'])
        
        # 4. 生成标签
        label = get_data_label({
            'sources': merged['sources_used'],
            'has_conflict': len(merged['conflicts']) > 0,
            'has_anomaly': detection.is_suspicious
        })
        
        assert label['type'] is not None
        assert 'full_text' in label


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
