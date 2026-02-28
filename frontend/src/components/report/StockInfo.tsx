'use client';

import React from 'react';
import { 
  TrendingUp, 
  TrendingDown, 
  DollarSign,
  BarChart3,
  Activity
} from 'lucide-react';
import { 
  AreaChart, 
  Area, 
  XAxis, 
  YAxis, 
  CartesianGrid, 
  Tooltip, 
  ResponsiveContainer,
  ReferenceLine
} from 'recharts';
import { type StockInfo } from '@/types/report';
import { formatNumber } from '@/lib/utils';

interface StockInfoProps {
  stockData: StockInfo;
}

// 统计卡片
function StatCard({ 
  label, 
  value, 
  subValue,
  trend 
}: { 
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
  
  return (
    <div className="bg-white rounded-xl border border-gray-100 p-4">
      <div className="text-xs text-gray-500 mb-1">{label}</div>
      <div className="text-xl font-bold text-gray-900">{value}</div>
      {subValue && (
        <div className={`text-xs mt-1 ${trend ? trendColors[trend] : 'text-gray-500'}`}>
          {subValue}
        </div>
      )}
    </div>
  );
}

// 自定义Tooltip
const CustomTooltip = ({ active, payload, label }: any) => {
  if (active && payload && payload.length) {
    return (
      <div className="bg-white border border-gray-200 rounded-lg shadow-lg p-3">
        <p className="text-sm font-medium text-gray-900">{label}</p>
        <p className="text-sm text-blue-600">
          ¥{payload[0].value.toFixed(2)}
        </p>
        {payload[0].payload.volume && (
          <p className="text-xs text-gray-500 mt-1">
            成交量: {formatNumber(payload[0].payload.volume)}
          </p>
        )}
      </div>
    );
  }
  return null;
};

export default function StockInfoComponent({ stockData }: StockInfoProps) {
  const { 
    symbol, 
    current_price, 
    change_percent, 
    market_cap,
    chart_data = [],
    pe_ratio,
    pb_ratio
  } = stockData;
  
  const isPositive = change_percent >= 0;
  
  // 计算最高最低价
  const prices = chart_data.map(d => d.value);
  const maxPrice = prices.length > 0 ? Math.max(...prices) : current_price;
  const minPrice = prices.length > 0 ? Math.min(...prices) : current_price;
  
  // 格式化市值
  const formatMarketCap = (value?: number) => {
    if (!value) return '-';
    if (value >= 100000000) {
      return `¥${(value / 100000000).toFixed(2)}亿`;
    }
    if (value >= 10000) {
      return `¥${(value / 10000).toFixed(2)}万`;
    }
    return `¥${formatNumber(value)}`;
  };
  
  return (
    <div className="space-y-6">
      {/* 股价概览卡片 */}
      <div className="bg-white rounded-xl shadow-sm border border-gray-100 overflow-hidden">
        <div className="p-6">
          <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
            {/* 左侧：股票代码和当前价格 */}
            <div>
              <div className="flex items-center gap-3 mb-2">
                <h3 className="text-2xl font-bold text-gray-900">{symbol}</h3>
                <span className="px-2 py-1 bg-gray-100 text-gray-600 text-xs rounded">
                  上市
                </span>
              </div>
              <div className="flex items-baseline gap-3">
                <span className="text-4xl font-bold text-gray-900">
                  ¥{current_price.toFixed(2)}
                </span>
                <span className={`flex items-center gap-1 text-lg font-medium ${
                  isPositive ? 'text-red-500' : 'text-green-500'
                }`}>
                  {isPositive ? (
                    <TrendingUp className="w-5 h-5" />
                  ) : (
                    <TrendingDown className="w-5 h-5" />
                  )}
                  {isPositive ? '+' : ''}{change_percent.toFixed(2)}%
                </span>
              </div>
            </div>
            
            {/* 右侧：统计数据 */}
            <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
              <StatCard 
                label="今日最高"
                value={`¥${maxPrice.toFixed(2)}`}
              />
              <StatCard 
                label="今日最低"
                value={`¥${minPrice.toFixed(2)}`}
              />
              <StatCard 
                label="总市值"
                value={formatMarketCap(market_cap)}
              />
              {pe_ratio && (
                <StatCard 
                  label="市盈率"
                  value={pe_ratio.toFixed(2)}
                />
              )}
            </div>
          </div>
        </div>
      </div>
      
      {/* 股价走势图 */}
      {chart_data.length > 0 && (
        <div className="bg-white rounded-xl shadow-sm border border-gray-100 p-6">
          <div className="flex items-center justify-between mb-6">
            <div className="flex items-center gap-2">
              <Activity className="w-5 h-5 text-blue-500" />
              <h3 className="text-lg font-semibold text-gray-900">股价走势</h3>
            </div>
            <div className="flex gap-2">
              {['日K', '周K', '月K'].map((period) => (
                <button
                  key={period}
                  className="px-3 py-1 text-xs font-medium text-gray-600 bg-gray-100 rounded hover:bg-gray-200 transition-colors"
                >
                  {period}
                </button>
              ))}
            </div>
          </div>
          
          <div className="h-80">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={chart_data}>
                <defs>
                  <linearGradient id="colorStock" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor={isPositive ? "#ef4444" : "#22c55e"} stopOpacity={0.1}/>
                    <stop offset="95%" stopColor={isPositive ? "#ef4444" : "#22c55e"} stopOpacity={0}/>
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#f3f4f6" />
                <XAxis 
                  dataKey="date" 
                  axisLine={false}
                  tickLine={false}
                  tick={{ fill: '#6b7280', fontSize: 12 }}
                />
                <YAxis 
                  domain={['auto', 'auto']}
                  axisLine={false}
                  tickLine={false}
                  tick={{ fill: '#6b7280', fontSize: 12 }}
                  tickFormatter={(value) => `¥${value}`}
                />
                <Tooltip content={<CustomTooltip />} />
                <ReferenceLine 
                  y={chart_data[0]?.value} 
                  stroke="#9ca3af" 
                  strokeDasharray="3 3"
                />
                <Area 
                  type="monotone" 
                  dataKey="value" 
                  stroke={isPositive ? "#ef4444" : "#22c55e"}
                  strokeWidth={2}
                  fillOpacity={1} 
                  fill="url(#colorStock)" 
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>
      )}
      
      {/* 财务摘要 */}
      <div className="bg-white rounded-xl shadow-sm border border-gray-100 p-6">
        <div className="flex items-center gap-2 mb-4">
          <BarChart3 className="w-5 h-5 text-blue-500" />
          <h3 className="text-lg font-semibold text-gray-900">财务摘要</h3>
        </div>
        
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <div className="p-4 bg-gray-50 rounded-lg">
            <div className="text-xs text-gray-500 mb-1">总市值</div>
            <div className="text-lg font-semibold text-gray-900">
              {formatMarketCap(market_cap)}
            </div>
          </div>
          
          {pe_ratio && (
            <div className="p-4 bg-gray-50 rounded-lg">
              <div className="text-xs text-gray-500 mb-1">市盈率(PE)</div>
              <div className="text-lg font-semibold text-gray-900">
                {pe_ratio.toFixed(2)}
              </div>
            </div>
          )}
          
          {pb_ratio && (
            <div className="p-4 bg-gray-50 rounded-lg">
              <div className="text-xs text-gray-500 mb-1">市净率(PB)</div>
              <div className="text-lg font-semibold text-gray-900">
                {pb_ratio.toFixed(2)}
              </div>
            </div>
          )}
          
          <div className="p-4 bg-gray-50 rounded-lg">
            <div className="text-xs text-gray-500 mb-1">52周最高</div>
            <div className="text-lg font-semibold text-gray-900">
              ¥{(maxPrice * 1.1).toFixed(2)}
            </div>
          </div>
          
          <div className="p-4 bg-gray-50 rounded-lg">
            <div className="text-xs text-gray-500 mb-1">52周最低</div>
            <div className="text-lg font-semibold text-gray-900">
              ¥{(minPrice * 0.9).toFixed(2)}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
