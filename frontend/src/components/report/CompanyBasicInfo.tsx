'use client';

import React from 'react';
import { 
  Building2, 
  User, 
  Coins, 
  Calendar, 
  Tag, 
  MapPin, 
  FileText,
  Globe,
  CheckCircle
} from 'lucide-react';
import { type BasicInfo } from '@/types/report';
import { formatDate } from '@/lib/utils';
import { DataBadge, type DataBadgeLevel } from '@/components/ui/DataBadge';

interface CompanyBasicInfoProps {
  basicInfo: BasicInfo;
  dataSource?: string;
  updateTime?: string;
  dataLabel?: {
    type: DataBadgeLevel;
    source?: string;
  };
}

// 信息项组件
function InfoItem({ 
  icon: Icon, 
  label, 
  value,
  fullWidth = false
}: { 
  icon: React.ElementType;
  label: string;
  value?: string;
  fullWidth?: boolean;
}) {
  if (!value) return null;
  
  return (
    <div className={`flex gap-2 sm:gap-3 ${fullWidth ? 'md:col-span-2' : ''}`}>
      <div className="flex-shrink-0 w-7 h-7 sm:w-8 sm:h-8 bg-blue-50 rounded-lg flex items-center justify-center">
        <Icon className="w-3.5 h-3.5 sm:w-4 sm:h-4 text-blue-500" />
      </div>
      <div className="flex-1 min-w-0">
        <div className="text-xs text-gray-500 mb-0.5">{label}</div>
        <div className={`text-xs sm:text-sm text-gray-900 ${fullWidth ? 'leading-relaxed' : 'truncate'}`}>
          {value}
        </div>
      </div>
    </div>
  );
}

export default function CompanyBasicInfo({ 
  basicInfo, 
  dataSource = '企业信息公示系统',
  updateTime,
  dataLabel
}: CompanyBasicInfoProps) {
  return (
    <div className="space-y-4 sm:space-y-6">
      {/* 工商信息卡片 */}
      <div className="bg-white rounded-xl shadow-sm border border-gray-100 overflow-hidden">
        <div className="px-4 sm:px-6 py-3 sm:py-4 border-b border-gray-100 bg-gray-50/50">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <Building2 className="w-4 h-4 sm:w-5 sm:h-5 text-blue-500" />
              <h3 className="text-sm sm:text-lg font-semibold text-gray-900">工商信息</h3>
            </div>
            {/* 数据可信度标签 */}
            {dataLabel && (
              <DataBadge 
                level={dataLabel.type || 'official'}
                source={dataLabel.source || dataSource}
                updateTime={updateTime}
                size="sm"
              />
            )}
          </div>
        </div>
        
        <div className="p-3 sm:p-6">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 sm:gap-6">
            <InfoItem 
              icon={Building2}
              label="企业名称"
              value={basicInfo.name}
            />
            
            {basicInfo.credit_code && (
              <InfoItem 
                icon={FileText}
                label="统一社会信用代码"
                value={basicInfo.credit_code}
              />
            )}
            
            {basicInfo.legal_person && (
              <InfoItem 
                icon={User}
                label="法定代表人"
                value={basicInfo.legal_person}
              />
            )}
            
            {basicInfo.registered_capital && (
              <InfoItem 
                icon={Coins}
                label="注册资本"
                value={basicInfo.registered_capital}
              />
            )}
            
            {basicInfo.establishment_date && (
              <InfoItem 
                icon={Calendar}
                label="成立日期"
                value={formatDate(basicInfo.establishment_date)}
              />
            )}
            
            <InfoItem 
              icon={CheckCircle}
              label="经营状态"
              value={basicInfo.status}
            />
            
            {basicInfo.company_type && (
              <InfoItem 
                icon={Tag}
                label="企业类型"
                value={basicInfo.company_type}
              />
            )}
            
            {basicInfo.industry && (
              <InfoItem 
                icon={Tag}
                label="所属行业"
                value={basicInfo.industry}
              />
            )}
            
            {basicInfo.address && (
              <InfoItem 
                icon={MapPin}
                label="注册地址"
                value={basicInfo.address}
                fullWidth
              />
            )}
            
            {basicInfo.business_scope && (
              <InfoItem 
                icon={FileText}
                label="经营范围"
                value={basicInfo.business_scope}
                fullWidth
              />
            )}
            
            {basicInfo.website && (
              <div className="flex gap-2 sm:gap-3 md:col-span-2">
                <div className="flex-shrink-0 w-7 h-7 sm:w-8 sm:h-8 bg-blue-50 rounded-lg flex items-center justify-center">
                  <Globe className="w-3.5 h-3.5 sm:w-4 sm:h-4 text-blue-500" />
                </div>
                <div className="flex-1 min-w-0">
                  <div className="text-xs text-gray-500 mb-0.5">官方网站</div>
                  <a 
                    href={basicInfo.website.startsWith('http') ? basicInfo.website : `https://${basicInfo.website}`}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="text-xs sm:text-sm text-blue-600 hover:text-blue-700 hover:underline break-all"
                  >
                    {basicInfo.website}
                  </a>
                </div>
              </div>
            )}
          </div>
        </div>
        
        {/* 数据来源和验证信息 */}
        <div className="px-4 sm:px-6 py-2.5 sm:py-3 bg-gray-50 border-t border-gray-100">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
            <div className="flex flex-wrap items-center gap-x-2 gap-y-1 text-xs text-gray-500">
              <span>数据来源: {dataSource}</span>
              {updateTime && <span>· 更新于 {formatDate(updateTime)}</span>}
            </div>
            {!dataLabel && (
              <DataBadge 
                level="official"
                source={dataSource}
                updateTime={updateTime}
                size="sm"
              />
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
