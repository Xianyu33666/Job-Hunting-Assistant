'use client';

import React from 'react';
import { 
  TrendingUp, 
  TrendingDown, 
  DollarSign,
  BarChart3,
  Users
} from 'lucide-react';
import { 
  BarChart, 
  Bar, 
  XAxis, 
  YAxis, 
  CartesianGrid, 
  Tooltip, 
  ResponsiveContainer,
  LineChart,
  Line,
  Area,
  AreaChart
} from 'recharts';
import { type SalaryData, type PositionSalary } from '@/types/report';
import { formatSalary, formatNumber } from '@/lib/utils';
import { DataBadge, type DataBadgeLevel } from '@/components/ui/DataBadge';

interface SalaryDataProps {
  salaryData: SalaryData;
  dataLabel?: {
    type: DataBadgeLevel;
    sampleCount?: number;
    source?: string;
  };
}

// 统计卡片
function StatCard({ 
  icon: Icon, 
  label, 
  value, 
  subValue,
  trend 
}: { 
  icon: React.ElementType;
  label: string;
  value: string;
  subValue?: string;
  trend?: 'up' | 'down' | 'neutral';
}) {
  const trendColors = {
    up: 'text-green-500',
    down: 'text-red-500',
    neutral: 'text-gray-500',
  };
  
  const TrendIcon = trend === 'up' ? TrendingUp : trend === 'down' ? TrendingDown : null;
  
  return (
    <div className="bg-white rounded-xl border border-gray-100 p-3 sm:p-5">
      <div className="flex items-start justify-between">
        <div className="min-w-0 flex-1">
          <div className="text-xs sm:text-sm text-gray-500 mb-0.5 sm:mb-1 truncate">{label}</div>
          <div className="text-lg sm:text-2xl font-bold text-gray-900 truncate">{value}</div>
          {subValue && (
            <div className="flex items-center gap-1 mt-0.5 sm:mt-1">
              {TrendIcon && trend && <TrendIcon className={`w-3 h-3 ${trendColors[trend as 'up' | 'down' | 'neutral']}`} />}
              <span className={`text-xs ${trend ? trendColors[trend] : 'text-gray-500'}`}>
                {subValue}
              </span>
            </div>
          )}
        </div>
        <div className="w-8 h-8 sm:w-10 sm:h-10 bg-blue-50 rounded-lg flex items-center justify-center flex-shrink-0 ml-2">
          <Icon className="w-4 h-4 sm:w-5 sm:h-5 text-blue-500" />
        </div>
      </div>
    </div>
  );
}

// 岗位薪资表格行
function PositionRow({ position }: { position: PositionSalary }) {
  return (
    <tr className="border-b border-gray-50 last:border-0 hover:bg-gray-50/50 transition-colors">
      <td className="py-2.5 sm:py-3 px-3 sm:px-4 text-xs sm:text-sm text-gray-900">{position.position}</td>
      <td className="py-2.5 sm:py-3 px-3 sm:px-4 text-xs sm:text-sm font-medium text-gray-900">
        {formatSalary(position.average_monthly)}
      </td>
      <td className="py-2.5 sm:py-3 px-3 sm:px-4 text-xs sm:text-sm text-gray-500">
        样本: {formatNumber(position.sample_count)}
      </td>
      <td className="py-2.5 sm:py-3 px-3 sm:px-4">
        <div className="w-16 sm:w-24 h-1.5 sm:h-2 bg-gray-100 rounded-full overflow-hidden">
          <div 
            className="h-full bg-blue-500 rounded-full"
            style={{ width: `${Math.min((position.average_monthly / 80000) * 100, 100)}%` }}
          />
        </div>
      </td>
    </tr>
  );
}

// 自定义Tooltip
const CustomTooltip = ({ active, payload, label }: any) => {
  if (active && payload && payload.length) {
    return (
      <div className="bg-white border border-gray-200 rounded-lg shadow-lg p-2 sm:p-3">
        <p className="text-xs sm:text-sm font-medium text-gray-900">{label}</p>
        <p className="text-xs sm:text-sm text-blue-600">
          ¥{formatNumber(payload[0].value)}
        </p>
      </div>
    );
  }
  return null;
};

// 岗位Tooltip
const PositionTooltip = ({ active, payload, label }: any) => {
  if (active && payload && payload.length) {
    const data = payload[0].payload;
    return (
      <div className="bg-white border border-gray-200 rounded-lg shadow-lg p-2 sm:p-3">
        <p className="text-xs sm:text-sm font-medium text-gray-900">{data.fullName || label}</p>
        <p className="text-xs sm:text-sm text-blue-600">
          ¥{formatNumber(payload[0].value)}
        </p>
      </div>
    );
  }
  return null;
};

export default function SalaryDataComponent({ salaryData, dataLabel }: SalaryDataProps) {
  const { average_monthly, median_monthly, range, sample_count, by_position, trend } = salaryData;
  
  // 根据样本量确定默认标签
  const getDefaultLabel = (): DataBadgeLevel => {
    if (sample_count >= 50) return 'estimated';
    if (sample_count >= 10) return 'unverified';
    return 'reference';
  };
  
  // 准备图表数据
  const chartData = trend.map(item => ({
    month: item.month,
    salary: item.value,
  }));
  
  const positionChartData = by_position.slice(0, 8).map(item => ({
    name: item.position.length > 6 ? item.position.slice(0, 6) + '...' : item.position,
    fullName: item.position,
    salary: item.average_monthly,
  }));
  
  return (
    <div className="space-y-4 sm:space-y-6">
      {/* 薪资概览卡片 */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-2 sm:gap-4">
        <StatCard 
          icon={DollarSign}
          label="平均月薪"
          value={formatSalary(average_monthly)}
        />
        <StatCard 
          icon={BarChart3}
          label="薪资中位数"
          value={formatSalary(median_monthly)}
        />
        <StatCard 
          icon={TrendingUp}
          label="薪资范围"
          value={`${formatSalary(range.min)}-${formatSalary(range.max)}`}
        />
        <StatCard 
          icon={Users}
          label="数据样本"
          value={formatNumber(sample_count)}
          subValue={sample_count >= 10 ? "样本量充足" : "样本量较少"}
        />
      </div>
      
      {/* 薪资趋势图 */}
      {trend.length > 0 && (
        <div className="bg-white rounded-xl shadow-sm border border-gray-100 p-4 sm:p-6">
          <div className="flex items-center gap-2 mb-4 sm:mb-6">
            <TrendingUp className="w-4 h-4 sm:w-5 sm:h-5 text-blue-500" />
            <h3 className="text-sm sm:text-lg font-semibold text-gray-900">薪资趋势 (近12个月)</h3>
          </div>
          <div className="h-48 sm:h-64">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={chartData} margin={{ top: 5, right: 5, bottom: 5, left: 0 }}>
                <defs>
                  <linearGradient id="colorSalary" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#3b82f6" stopOpacity={0.1}/>
                    <stop offset="95%" stopColor="#3b82f6" stopOpacity={0}/>
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#f3f4f6" />
                <XAxis 
                  dataKey="month" 
                  axisLine={false}
                  tickLine={false}
                  tick={{ fill: '#6b7280', fontSize: 10 }}
                  interval={2}
                />
                <YAxis 
                  axisLine={false}
                  tickLine={false}
                  tick={{ fill: '#6b7280', fontSize: 10 }}
                  tickFormatter={(value) => `¥${value/1000}k`}
                  width={50}
                />
                <Tooltip content={<CustomTooltip />} />
                <Area 
                  type="monotone" 
                  dataKey="salary" 
                  stroke="#3b82f6" 
                  strokeWidth={2}
                  fillOpacity={1} 
                  fill="url(#colorSalary)" 
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>
      )}
      
      {/* 各岗位薪资 */}
      <div className="bg-white rounded-xl shadow-sm border border-gray-100 overflow-hidden">
        <div className="px-4 sm:px-6 py-3 sm:py-4 border-b border-gray-100 bg-gray-50/50">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <BarChart3 className="w-4 h-4 sm:w-5 sm:h-5 text-blue-500" />
              <h3 className="text-sm sm:text-lg font-semibold text-gray-900">各岗位平均薪资</h3>
            </div>
            {/* 数据可信度标签 */}
            <DataBadge 
              level={dataLabel?.type || getDefaultLabel()}
              source={dataLabel?.source || "招聘平台聚合"}
              sampleSize={dataLabel?.sampleCount || sample_count}
              size="sm"
            />
          </div>
        </div>
        
        {/* 岗位薪资图表 */}
        <div className="p-3 sm:p-6 border-b border-gray-100">
          <div className="h-48 sm:h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={positionChartData} layout="vertical" margin={{ top: 5, right: 5, bottom: 5, left: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#f3f4f6" horizontal={false} />
                <XAxis 
                  type="number" 
                  axisLine={false}
                  tickLine={false}
                  tick={{ fill: '#6b7280', fontSize: 10 }}
                  tickFormatter={(value) => `¥${value/1000}k`}
                />
                <YAxis 
                  type="category" 
                  dataKey="name"
                  axisLine={false}
                  tickLine={false}
                  tick={{ fill: '#6b7280', fontSize: 10 }}
                  width={60}
                />
                <Tooltip content={<PositionTooltip />} />
                <Bar 
                  dataKey="salary" 
                  fill="#3b82f6" 
                  radius={[0, 4, 4, 0]}
                  barSize={16}
                />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
        
        {/* 数据来源说明 */}
        <div className="px-4 sm:px-6 py-2.5 sm:py-3 bg-gray-50 border-t border-gray-100">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-1 text-xs text-gray-500">
            <span>数据来源: 看准网、脉脉、Boss直聘等</span>
            <span>* 薪资数据基于用户主动分享，仅供参考</span>
          </div>
        </div>
        
        {/* 岗位薪资表格 - 移动端可横向滚动 */}
        <div className="overflow-x-auto">
          <table className="w-full min-w-[400px]">
            <thead className="bg-gray-50/50">
              <tr className="text-left text-xs text-gray-500 uppercase">
                <th className="py-2.5 sm:py-3 px-3 sm:px-4 font-medium">岗位名称</th>
                <th className="py-2.5 sm:py-3 px-3 sm:px-4 font-medium">平均月薪</th>
                <th className="py-2.5 sm:py-3 px-3 sm:px-4 font-medium">数据样本</th>
                <th className="py-2.5 sm:py-3 px-3 sm:px-4 font-medium">薪资水平</th>
              </tr>
            </thead>
            <tbody>
              {by_position.map((position) => (
                <PositionRow key={position.position} position={position} />
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
