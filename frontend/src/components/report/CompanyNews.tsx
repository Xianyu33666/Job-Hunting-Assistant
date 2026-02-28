'use client';

import React from 'react';
import { 
  Newspaper, 
  TrendingUp, 
  TrendingDown, 
  Minus,
  ExternalLink,
  Calendar
} from 'lucide-react';
import { 
  PieChart, 
  Pie, 
  Cell, 
  ResponsiveContainer, 
  Tooltip 
} from 'recharts';
import { type NewsItem, type NewsSentiment } from '@/types/report';
import { formatDate, getSentimentColor, getSentimentText } from '@/lib/utils';

interface CompanyNewsProps {
  sentiment: NewsSentiment;
  news: NewsItem[];
}

const SENTIMENT_COLORS = {
  positive: '#22c55e',
  neutral: '#9ca3af',
  negative: '#ef4444',
};

// 情感分析饼图
function SentimentPieChart({ sentiment }: { sentiment: NewsSentiment }) {
  const data = [
    { name: '正面', value: sentiment.positive, key: 'positive' },
    { name: '中性', value: sentiment.neutral, key: 'neutral' },
    { name: '负面', value: sentiment.negative, key: 'negative' },
  ].filter(d => d.value > 0);
  
  const total = sentiment.positive + sentiment.neutral + sentiment.negative;
  
  return (
    <div className="flex flex-col sm:flex-row items-center gap-4 sm:gap-8">
      <div className="w-32 h-32 sm:w-40 sm:h-40">
        <ResponsiveContainer width="100%" height="100%">
          <PieChart>
            <Pie
              data={data}
              cx="50%"
              cy="50%"
              innerRadius={30}
              outerRadius={55}
              paddingAngle={2}
              dataKey="value"
            >
              {data.map((entry) => (
                <Cell 
                  key={entry.key} 
                  fill={SENTIMENT_COLORS[entry.key as keyof typeof SENTIMENT_COLORS]} 
                />
              ))}
            </Pie>
            <Tooltip 
              formatter={(value) => [`${value}条 (${(((value as number)/total)*100).toFixed(1)}%)`, '数量']}
            />
          </PieChart>
        </ResponsiveContainer>
      </div>
      
      <div className="space-y-2 sm:space-y-3">
        {data.map((item) => (
          <div key={item.key} className="flex items-center gap-2">
            <div 
              className="w-3 h-3 rounded-full"
              style={{ backgroundColor: SENTIMENT_COLORS[item.key as keyof typeof SENTIMENT_COLORS] }}
            />
            <span className="text-xs sm:text-sm text-gray-600 w-10">{item.name}</span>
            <span className="text-xs sm:text-sm font-medium text-gray-900">
              {item.value}条 ({((item.value/total)*100).toFixed(1)}%)
            </span>
          </div>
        ))}
      </div>
    </div>
  );
}

// 新闻项
function NewsCard({ news }: { news: NewsItem }) {
  const sentimentConfig = {
    positive: { icon: TrendingUp, color: 'text-green-500', bg: 'bg-green-50' },
    neutral: { icon: Minus, color: 'text-gray-500', bg: 'bg-gray-50' },
    negative: { icon: TrendingDown, color: 'text-red-500', bg: 'bg-red-50' },
  };
  
  const config = sentimentConfig[news.sentiment];
  const SentimentIcon = config.icon;
  
  return (
    <div className="flex gap-2 sm:gap-4 p-3 sm:p-4 bg-white rounded-lg border border-gray-100 hover:shadow-md transition-shadow">
      {/* 情感图标 */}
      <div className={`flex-shrink-0 w-8 h-8 sm:w-10 sm:h-10 ${config.bg} rounded-lg flex items-center justify-center`}>
        <SentimentIcon className={`w-4 h-4 sm:w-5 sm:h-5 ${config.color}`} />
      </div>
      
      {/* 内容 */}
      <div className="flex-1 min-w-0">
        <div className="flex items-start justify-between gap-2">
          <h4 className="text-xs sm:text-sm font-medium text-gray-900 leading-snug flex-1">
            {news.url ? (
              <a 
                href={news.url}
                target="_blank"
                rel="noopener noreferrer"
                className="hover:text-blue-600 transition-colors"
              >
                {news.title}
              </a>
            ) : (
              news.title
            )}
          </h4>
          {news.url && (
            <ExternalLink className="w-3.5 h-3.5 sm:w-4 sm:h-4 text-gray-400 flex-shrink-0 mt-0.5" />
          )}
        </div>
        
        {news.summary && (
          <p className="text-xs text-gray-500 mt-1 line-clamp-2">
            {news.summary}
          </p>
        )}
        
        <div className="flex flex-wrap items-center gap-2 sm:gap-4 mt-1.5 sm:mt-2 text-xs text-gray-400">
          <span className="flex items-center gap-1">
            <Calendar className="w-3 h-3" />
            {formatDate(news.date)}
          </span>
          <span className="truncate max-w-[80px] sm:max-w-none">{news.source}</span>
          <span className={`px-1.5 sm:px-2 py-0.5 rounded-full text-xs ${getSentimentColor(news.sentiment)}`}>
            {getSentimentText(news.sentiment)}
          </span>
        </div>
      </div>
    </div>
  );
}

// 时间线组件
function NewsTimeline({ news }: { news: NewsItem[] }) {
  const groupedNews = news.reduce((acc, item) => {
    const date = item.date.slice(0, 7); // YYYY-MM
    if (!acc[date]) acc[date] = [];
    acc[date].push(item);
    return acc;
  }, {} as Record<string, NewsItem[]>);
  
  return (
    <div className="space-y-4 sm:space-y-6">
      {Object.entries(groupedNews).map(([date, items]) => (
        <div key={date}>
          <div className="flex items-center gap-2 mb-2 sm:mb-3">
            <div className="w-2 h-2 bg-blue-500 rounded-full" />
            <span className="text-xs sm:text-sm font-medium text-gray-900">{date}</span>
            <span className="text-xs text-gray-500">({items.length}条)</span>
          </div>
          <div className="space-y-2 sm:space-y-3 ml-1 pl-2 sm:pl-3 border-l-2 border-gray-100">
            {items.map((item) => (
              <NewsCard key={item.id} news={item} />
            ))}
          </div>
        </div>
      ))}
    </div>
  );
}

export default function CompanyNews({ sentiment, news }: CompanyNewsProps) {
  const totalNews = sentiment.positive + sentiment.neutral + sentiment.negative;
  
  return (
    <div className="space-y-4 sm:space-y-6">
      {/* 情感分析概览 */}
      <div className="bg-white rounded-xl shadow-sm border border-gray-100 p-4 sm:p-6">
        <div className="flex items-center gap-2 mb-4 sm:mb-6">
          <TrendingUp className="w-4 h-4 sm:w-5 sm:h-5 text-blue-500" />
          <h3 className="text-sm sm:text-lg font-semibold text-gray-900">舆情情感分析</h3>
          <span className="text-xs sm:text-sm text-gray-500 ml-auto">
            共 {totalNews} 条新闻
          </span>
        </div>
        
        <SentimentPieChart sentiment={sentiment} />
      </div>
      
      {/* 新闻时间线 */}
      <div className="bg-white rounded-xl shadow-sm border border-gray-100 overflow-hidden">
        <div className="px-4 sm:px-6 py-3 sm:py-4 border-b border-gray-100 bg-gray-50/50">
          <div className="flex items-center gap-2">
            <Newspaper className="w-4 h-4 sm:w-5 sm:h-5 text-blue-500" />
            <h3 className="text-sm sm:text-lg font-semibold text-gray-900">近期重要新闻</h3>
          </div>
        </div>
        
        <div className="p-3 sm:p-6">
          {news.length > 0 ? (
            <NewsTimeline news={news} />
          ) : (
            <div className="text-center py-8 sm:py-12 text-gray-500 text-sm">
              暂无相关新闻数据
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
