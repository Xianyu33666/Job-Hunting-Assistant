'use client';

import React from 'react';
import { 
  AlertTriangle, 
  Scale, 
  AlertCircle,
  FileText,
  Shield
} from 'lucide-react';
import { type RiskAssessment, type LegalCase, type RiskItem, type NewsItem } from '@/types/report';
import { 
  getRiskLevelColor, 
  getRiskLevelText, 
  getRiskLevelEmoji,
  formatDate 
} from '@/lib/utils';

interface RiskAlertsProps {
  riskData: RiskAssessment;
}

// 风险等级卡片
function RiskLevelCard({ level }: { level: 'low' | 'medium' | 'high' }) {
  return (
    <div className={`rounded-xl p-4 sm:p-6 border-2 ${getRiskLevelColor(level)}`}>
      <div className="flex items-center gap-2 sm:gap-3">
        <div className="text-2xl sm:text-4xl">{getRiskLevelEmoji(level)}</div>
        <div>
          <div className="text-xs sm:text-sm opacity-80">整体风险等级</div>
          <div className="text-lg sm:text-2xl font-bold">{getRiskLevelText(level)}</div>
        </div>
      </div>
    </div>
  );
}

// 法律诉讼项
function LegalCaseCard({ case: legalCase }: { case: LegalCase }) {
  return (
    <div className="flex gap-2 sm:gap-4 p-3 sm:p-4 bg-white rounded-lg border border-gray-100">
      <div className={`flex-shrink-0 w-8 h-8 sm:w-10 sm:h-10 rounded-lg flex items-center justify-center ${
        legalCase.role === 'defendant' ? 'bg-red-50' : 'bg-blue-50'
      }`}>
        <Scale className={`w-4 h-4 sm:w-5 sm:h-5 ${
          legalCase.role === 'defendant' ? 'text-red-500' : 'text-blue-500'
        }`} />
      </div>
      <div className="flex-1 min-w-0">
        <div className="flex flex-wrap items-center gap-1.5 sm:gap-2 mb-0.5 sm:mb-1">
          <span className="font-medium text-gray-900 text-sm">{legalCase.case_type}</span>
          <span className={`text-xs px-1.5 sm:px-2 py-0.5 rounded-full ${
            legalCase.role === 'defendant' 
              ? 'bg-red-100 text-red-700' 
              : 'bg-blue-100 text-blue-700'
          }`}>
            {legalCase.role === 'defendant' ? '被告' : '原告'}
          </span>
        </div>
        {legalCase.case_no && (
          <div className="text-xs text-gray-500 mb-0.5 sm:mb-1 truncate">
            案号: {legalCase.case_no}
          </div>
        )}
        {legalCase.description && (
          <div className="text-xs sm:text-sm text-gray-600 mt-1.5 sm:mt-2">
            {legalCase.description}
          </div>
        )}
        {legalCase.date && (
          <div className="text-xs text-gray-400 mt-1.5 sm:mt-2">
            {formatDate(legalCase.date)}
          </div>
        )}
      </div>
    </div>
  );
}

// 经营风险项
function OperationalRiskCard({ risk }: { risk: RiskItem }) {
  const severityColors = {
    low: 'bg-yellow-50 text-yellow-700 border-yellow-200',
    medium: 'bg-orange-50 text-orange-700 border-orange-200',
    high: 'bg-red-50 text-red-700 border-red-200',
  };
  
  return (
    <div className={`flex gap-2 sm:gap-3 p-3 sm:p-4 rounded-lg border ${severityColors[risk.severity]}`}>
      <AlertCircle className="w-4 h-4 sm:w-5 sm:h-5 flex-shrink-0 mt-0.5" />
      <div className="min-w-0">
        <div className="font-medium text-sm">{risk.type}</div>
        <div className="text-xs sm:text-sm opacity-80 mt-0.5 sm:mt-1">{risk.description}</div>
        {risk.date && (
          <div className="text-xs opacity-60 mt-1 sm:mt-2">
            {formatDate(risk.date)}
          </div>
        )}
      </div>
    </div>
  );
}

// 负面新闻项
function NegativeNewsCard({ news }: { news: NewsItem }) {
  return (
    <div className="flex gap-2 sm:gap-4 p-3 sm:p-4 bg-red-50 rounded-lg border border-red-100">
      <FileText className="w-4 h-4 sm:w-5 sm:h-5 text-red-500 flex-shrink-0 mt-0.5" />
      <div className="flex-1 min-w-0">
        <div className="font-medium text-red-900 text-sm">{news.title}</div>
        {news.summary && (
          <div className="text-xs sm:text-sm text-red-700 mt-0.5 sm:mt-1">{news.summary}</div>
        )}
        <div className="flex flex-wrap items-center gap-2 sm:gap-3 mt-1.5 sm:mt-2 text-xs text-red-600">
          <span>{formatDate(news.date)}</span>
          <span>{news.source}</span>
        </div>
      </div>
    </div>
  );
}

export default function RiskAlerts({ riskData }: RiskAlertsProps) {
  const { level, legal_cases = [], operational_risks = [], negative_news = [] } = riskData;
  
  return (
    <div className="space-y-4 sm:space-y-6">
      {/* 风险等级概览 */}
      <RiskLevelCard level={level} />
      
      {/* 法律诉讼 */}
      {legal_cases.length > 0 && (
        <div className="bg-white rounded-xl shadow-sm border border-gray-100 overflow-hidden">
          <div className="px-4 sm:px-6 py-3 sm:py-4 border-b border-gray-100 bg-gray-50/50">
            <div className="flex items-center gap-2">
              <Scale className="w-4 h-4 sm:w-5 sm:h-5 text-blue-500" />
              <h3 className="text-sm sm:text-lg font-semibold text-gray-900">法律诉讼</h3>
              <span className="text-xs sm:text-sm text-gray-500 ml-auto">
                共 {legal_cases.length} 起
              </span>
            </div>
          </div>
          
          <div className="p-3 sm:p-6 space-y-3 sm:space-y-4">
            {/* 统计 */}
            <div className="grid grid-cols-2 gap-2 sm:gap-4 mb-3 sm:mb-4">
              <div className="bg-red-50 rounded-lg p-3 sm:p-4 text-center">
                <div className="text-xl sm:text-2xl font-bold text-red-600">
                  {legal_cases.filter(c => c.role === 'defendant').length}
                </div>
                <div className="text-xs sm:text-sm text-red-700">作为被告</div>
              </div>
              <div className="bg-blue-50 rounded-lg p-3 sm:p-4 text-center">
                <div className="text-xl sm:text-2xl font-bold text-blue-600">
                  {legal_cases.filter(c => c.role === 'plaintiff').length}
                </div>
                <div className="text-xs sm:text-sm text-blue-700">作为原告</div>
              </div>
            </div>
            
            {/* 案件列表 */}
            <div className="space-y-2 sm:space-y-3">
              {legal_cases.slice(0, 5).map((legalCase) => (
                <LegalCaseCard key={legalCase.id} case={legalCase} />
              ))}
            </div>
            
            {legal_cases.length > 5 && (
              <button className="w-full py-2.5 sm:py-3 text-center text-blue-600 hover:text-blue-700 text-xs sm:text-sm font-medium border border-dashed border-blue-200 rounded-lg hover:bg-blue-50 transition-colors touch-target">
                查看更多 ({legal_cases.length - 5})
              </button>
            )}
          </div>
        </div>
      )}
      
      {/* 经营风险 */}
      {operational_risks.length > 0 && (
        <div className="bg-white rounded-xl shadow-sm border border-gray-100 overflow-hidden">
          <div className="px-4 sm:px-6 py-3 sm:py-4 border-b border-gray-100 bg-gray-50/50">
            <div className="flex items-center gap-2">
              <AlertTriangle className="w-4 h-4 sm:w-5 sm:h-5 text-orange-500" />
              <h3 className="text-sm sm:text-lg font-semibold text-gray-900">经营风险</h3>
            </div>
          </div>
          
          <div className="p-3 sm:p-6 space-y-2 sm:space-y-3">
            {operational_risks.map((risk, index) => (
              <OperationalRiskCard key={index} risk={risk} />
            ))}
          </div>
        </div>
      )}
      
      {/* 负面舆情 */}
      {negative_news.length > 0 && (
        <div className="bg-white rounded-xl shadow-sm border border-gray-100 overflow-hidden">
          <div className="px-4 sm:px-6 py-3 sm:py-4 border-b border-gray-100 bg-gray-50/50">
            <div className="flex items-center gap-2">
              <FileText className="w-4 h-4 sm:w-5 sm:h-5 text-red-500" />
              <h3 className="text-sm sm:text-lg font-semibold text-gray-900">负面舆情</h3>
            </div>
          </div>
          
          <div className="p-3 sm:p-6 space-y-2 sm:space-y-3">
            {negative_news.map((news) => (
              <NegativeNewsCard key={news.id} news={news} />
            ))}
          </div>
        </div>
      )}
      
      {/* 无风险提示 */}
      {level === 'low' && legal_cases.length === 0 && operational_risks.length === 0 && negative_news.length === 0 && (
        <div className="bg-green-50 border border-green-200 rounded-xl p-6 sm:p-8 text-center">
          <div className="w-12 h-12 sm:w-16 sm:h-16 bg-green-100 rounded-full flex items-center justify-center mx-auto mb-3 sm:mb-4">
            <Shield className="w-6 h-6 sm:w-8 sm:h-8 text-green-600" />
          </div>
          <h3 className="text-base sm:text-lg font-semibold text-green-800 mb-1 sm:mb-2">暂未发现明显风险</h3>
          <p className="text-green-700 text-xs sm:text-sm">
            根据当前数据分析，该企业暂无法律诉讼、经营风险和负面舆情记录
          </p>
        </div>
      )}
    </div>
  );
}
