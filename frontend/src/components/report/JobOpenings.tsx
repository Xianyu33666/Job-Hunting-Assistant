'use client';

import React, { useState } from 'react';
import { 
  Briefcase, 
  MapPin, 
  GraduationCap, 
  Clock,
  ExternalLink,
  Filter,
  ChevronDown
} from 'lucide-react';
import { type JobOpeningsData, type JobPosition } from '@/types/report';
import { formatSalary } from '@/lib/utils';

interface JobOpeningsProps {
  jobData: JobOpeningsData;
}

// 平台图标颜色
const sourceColors: Record<string, string> = {
  'Boss直聘': 'bg-green-500',
  '拉勾': 'bg-orange-500',
  '猎聘': 'bg-purple-500',
  '智联招聘': 'bg-blue-500',
  '前程无忧': 'bg-red-500',
};

// 岗位卡片
function JobCard({ job }: { job: JobPosition }) {
  const sourceColor = sourceColors[job.source] || 'bg-gray-500';
  
  return (
    <div className="bg-white rounded-lg border border-gray-100 p-3 sm:p-5 hover:shadow-md transition-shadow">
      <div className="flex flex-col gap-3">
        {/* 标题和来源 */}
        <div className="flex items-start justify-between gap-2">
          <h4 className="text-sm sm:text-lg font-semibold text-gray-900 flex-1 min-w-0 truncate">{job.title}</h4>
          <span className={`text-xs px-1.5 sm:px-2 py-0.5 rounded-full text-white ${sourceColor} flex-shrink-0`}>
            <span className="hidden sm:inline">{job.source}</span>
            <span className="sm:hidden">{job.source.slice(0, 2)}</span>
          </span>
        </div>
        
        {/* 岗位信息 */}
        <div className="flex flex-wrap gap-2 sm:gap-3 text-xs sm:text-sm text-gray-500">
          <span className="flex items-center gap-1">
            <MapPin className="w-3 h-3 sm:w-4 sm:h-4" />
            {job.location}
          </span>
          <span className="flex items-center gap-1">
            <Clock className="w-3 h-3 sm:w-4 sm:h-4" />
            {job.experience_requirement}
          </span>
          <span className="flex items-center gap-1">
            <GraduationCap className="w-3 h-3 sm:w-4 sm:h-4" />
            {job.education_requirement}
          </span>
        </div>
        
        {/* 薪资和操作 */}
        <div className="flex items-center justify-between gap-2 pt-1 sm:pt-0">
          <div>
            <div className="text-base sm:text-xl font-bold text-blue-600">
              {formatSalary(job.salary_range.min)}-{formatSalary(job.salary_range.max)}
            </div>
            <div className="text-xs text-gray-400">参考薪资</div>
          </div>
          
          <a
            href={job.source_url}
            target="_blank"
            rel="noopener noreferrer"
            className="flex items-center gap-1 px-2.5 sm:px-4 py-1.5 sm:py-2 bg-blue-50 text-blue-600 rounded-lg hover:bg-blue-100 transition-colors text-xs sm:text-sm font-medium touch-target"
          >
            <span className="hidden sm:inline">查看详情</span>
            <span className="sm:hidden">查看</span>
            <ExternalLink className="w-3 h-3 sm:w-4 sm:h-4" />
          </a>
        </div>
        
        {/* 发布日期 */}
        {job.publish_date && (
          <div className="text-xs text-gray-400">
            发布于 {job.publish_date}
          </div>
        )}
      </div>
    </div>
  );
}

export default function JobOpenings({ jobData }: JobOpeningsProps) {
  const [selectedCategory, setSelectedCategory] = useState<string | null>(null);
  const [showAll, setShowAll] = useState(false);
  
  const { total_count, categories, positions } = jobData;
  
  // 按分类筛选岗位
  const filteredPositions = selectedCategory 
    ? positions.filter(p => {
        // 简化处理：根据岗位标题关键词匹配分类
        const category = categories.find(c => c.name === selectedCategory);
        return category && p.title.includes(selectedCategory);
      })
    : positions;
  
  // 显示的岗位数量
  const displayPositions = showAll ? filteredPositions : filteredPositions.slice(0, 10);
  
  return (
    <div className="space-y-4 sm:space-y-6">
      {/* 统计概览 */}
      <div className="bg-gradient-to-r from-blue-500 to-blue-600 rounded-xl p-4 sm:p-6 text-white">
        <div className="flex items-center gap-3 sm:gap-4">
          <div className="w-10 h-10 sm:w-14 sm:h-14 bg-white/20 rounded-lg sm:rounded-xl flex items-center justify-center flex-shrink-0">
            <Briefcase className="w-5 h-5 sm:w-7 sm:h-7" />
          </div>
          <div className="min-w-0">
            <div className="text-2xl sm:text-3xl font-bold">{total_count.toLocaleString()}</div>
            <div className="text-blue-100 text-sm sm:text-base">在招岗位</div>
          </div>
        </div>
      </div>
      
      {/* 岗位分类 - 移动端横向滚动 */}
      <div className="bg-white rounded-xl shadow-sm border border-gray-100 p-4 sm:p-6">
        <div className="flex items-center gap-2 mb-3 sm:mb-4">
          <Filter className="w-4 h-4 sm:w-5 sm:h-5 text-gray-500" />
          <h3 className="font-semibold text-gray-900 text-sm sm:text-base">岗位分类</h3>
        </div>
        <div className="flex flex-wrap gap-2">
          <button
            onClick={() => setSelectedCategory(null)}
            className={`px-2.5 sm:px-4 py-1.5 sm:py-2 rounded-lg text-xs sm:text-sm font-medium transition-colors touch-target ${
              selectedCategory === null 
                ? 'bg-blue-500 text-white' 
                : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
            }`}
          >
            全部 <span className="hidden sm:inline">({total_count})</span>
          </button>
          {categories.map((category) => (
            <button
              key={category.name}
              onClick={() => setSelectedCategory(
                selectedCategory === category.name ? null : category.name
              )}
              className={`px-2.5 sm:px-4 py-1.5 sm:py-2 rounded-lg text-xs sm:text-sm font-medium transition-colors touch-target ${
                selectedCategory === category.name 
                  ? 'bg-blue-500 text-white' 
                  : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
              }`}
            >
              {category.name} <span className="hidden sm:inline">({category.count})</span>
            </button>
          ))}
        </div>
      </div>
      
      {/* 岗位列表 */}
      <div className="space-y-3 sm:space-y-4">
        <div className="flex items-center justify-between">
          <h3 className="text-sm sm:text-lg font-semibold text-gray-900">
            岗位列表
            <span className="text-xs sm:text-sm font-normal text-gray-500 ml-1 sm:ml-2">
              ({filteredPositions.length})
            </span>
          </h3>
        </div>
        
        {displayPositions.map((position) => (
          <JobCard key={position.id} job={position} />
        ))}
        
        {filteredPositions.length > 10 && !showAll && (
          <button
            onClick={() => setShowAll(true)}
            className="w-full py-2.5 sm:py-3 bg-gray-50 text-gray-600 rounded-lg hover:bg-gray-100 transition-colors text-xs sm:text-sm font-medium touch-target"
          >
            显示更多岗位 ({filteredPositions.length - 10})
          </button>
        )}
        
        {filteredPositions.length === 0 && (
          <div className="text-center py-8 sm:py-12 text-gray-500 text-sm">
            暂无该分类的岗位数据
          </div>
        )}
      </div>
    </div>
  );
}
