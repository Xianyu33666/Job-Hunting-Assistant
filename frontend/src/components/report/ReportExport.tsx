'use client';

import React, { useState } from 'react';
import { 
  Download, 
  FileText, 
  FileCode, 
  Printer,
  Check,
  Loader2
} from 'lucide-react';
import { type CompanyReport, type ExportFormat } from '@/types/report';
import { 
  exportToJson, 
  exportToMarkdown, 
  printToPdf,
  generateReportMarkdown 
} from '@/lib/utils';

interface ReportExportProps {
  report: CompanyReport;
}

export default function ReportExport({ report }: ReportExportProps) {
  const [exporting, setExporting] = useState<ExportFormat | null>(null);
  const [showSuccess, setShowSuccess] = useState<ExportFormat | null>(null);
  
  const handleExport = async (format: ExportFormat) => {
    setExporting(format);
    
    try {
      switch (format) {
        case 'pdf':
          // 延迟一点以显示加载状态
          await new Promise(resolve => setTimeout(resolve, 500));
          printToPdf();
          break;
          
        case 'markdown':
          const markdown = generateReportMarkdown(report);
          exportToMarkdown(markdown, `${report.company_name}_调研报告.md`);
          break;
          
        case 'json':
          exportToJson(report, `${report.company_name}_调研数据.json`);
          break;
      }
      
      setShowSuccess(format);
      setTimeout(() => setShowSuccess(null), 2000);
    } catch (error) {
      console.error('导出失败:', error);
    } finally {
      setExporting(null);
    }
  };
  
  const exportOptions = [
    {
      format: 'pdf' as ExportFormat,
      label: 'PDF报告',
      description: '适合打印和分享',
      icon: Printer,
      color: 'bg-red-50 text-red-600 hover:bg-red-100 border-red-200',
    },
    {
      format: 'markdown' as ExportFormat,
      label: 'Markdown',
      description: '适合编辑和二次创作',
      icon: FileText,
      color: 'bg-blue-50 text-blue-600 hover:bg-blue-100 border-blue-200',
    },
    {
      format: 'json' as ExportFormat,
      label: 'JSON数据',
      description: '包含完整原始数据',
      icon: FileCode,
      color: 'bg-gray-50 text-gray-600 hover:bg-gray-100 border-gray-200',
    },
  ];
  
  return (
    <div className="space-y-4">
      <div className="flex items-center gap-2 mb-4">
        <Download className="w-5 h-5 text-gray-500" />
        <h3 className="font-semibold text-gray-900">导出报告</h3>
      </div>
      
      <div className="space-y-3">
        {exportOptions.map((option) => {
          const Icon = option.icon;
          const isExporting = exporting === option.format;
          const isSuccess = showSuccess === option.format;
          
          return (
            <button
              key={option.format}
              onClick={() => handleExport(option.format)}
              disabled={isExporting}
              className={`w-full flex items-center gap-3 p-4 rounded-xl border transition-all ${
                isSuccess 
                  ? 'bg-green-50 border-green-200 text-green-700' 
                  : option.color
              }`}
            >
              <div className={`w-10 h-10 rounded-lg flex items-center justify-center ${
                isSuccess ? 'bg-green-100' : 'bg-white/50'
              }`}>
                {isExporting ? (
                  <Loader2 className="w-5 h-5 animate-spin" />
                ) : isSuccess ? (
                  <Check className="w-5 h-5" />
                ) : (
                  <Icon className="w-5 h-5" />
                )}
              </div>
              
              <div className="flex-1 text-left">
                <div className="font-medium">
                  {isSuccess ? '导出成功' : option.label}
                </div>
                <div className="text-xs opacity-70">
                  {option.description}
                </div>
              </div>
            </button>
          );
        })}
      </div>
    </div>
  );
}
