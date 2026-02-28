'use client';

import React, { useState } from 'react';
import { 
  Share2, 
  Link, 
  QrCode,
  Check,
  Copy,
  X
} from 'lucide-react';
import { QRCodeSVG } from 'qrcode.react';
import { generateShareUrl, copyToClipboard } from '@/lib/utils';

interface ReportShareProps {
  taskId: string;
  companyName: string;
}

export default function ReportShare({ taskId, companyName }: ReportShareProps) {
  const [copied, setCopied] = useState(false);
  const [showQR, setShowQR] = useState(false);
  
  const shareUrl = generateShareUrl(taskId);
  
  const handleCopyLink = async () => {
    const success = await copyToClipboard(shareUrl);
    if (success) {
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    }
  };
  
  const shareOptions = [
    {
      name: '微信',
      icon: (
        <svg className="w-5 h-5" viewBox="0 0 24 24" fill="currentColor">
          <path d="M8.691 2.188C3.891 2.188 0 5.476 0 9.53c0 2.212 1.17 4.203 3.002 5.55a.59.59 0 0 1 .213.665l-.39 1.48c-.019.07-.048.141-.048.213 0 .163.13.295.29.295a.326.326 0 0 0 .167-.054l1.903-1.114a.864.864 0 0 1 .717-.098 10.16 10.16 0 0 0 2.837.403c.276 0 .543-.027.811-.05-.857-2.578.157-4.972 1.932-6.446 1.703-1.415 3.882-1.98 5.853-1.838-.576-3.583-4.196-6.348-8.596-6.348zM5.785 5.991c.642 0 1.162.529 1.162 1.18a1.17 1.17 0 0 1-1.162 1.178A1.17 1.17 0 0 1 4.623 7.17c0-.651.52-1.18 1.162-1.18zm5.813 0c.642 0 1.162.529 1.162 1.18a1.17 1.17 0 0 1-1.162 1.178 1.17 1.17 0 0 1-1.162-1.178c0-.651.52-1.18 1.162-1.18zm5.34 2.867c-1.797-.052-3.746.512-5.28 1.786-1.72 1.428-2.687 3.72-1.78 6.22.942 2.453 3.666 4.229 6.884 4.229.826 0 1.622-.12 2.361-.336a.722.722 0 0 1 .598.082l1.584.926a.272.272 0 0 0 .14.047c.134 0 .24-.111.24-.247 0-.06-.023-.12-.038-.177l-.327-1.233a.582.582 0 0 1-.023-.156.49.49 0 0 1 .201-.398C23.024 18.48 24 16.82 24 14.98c0-3.21-2.931-5.837-6.656-6.088V8.89c-.135-.01-.269-.03-.407-.032zm-2.53 3.274c.535 0 .969.44.969.982a.976.976 0 0 1-.969.983.976.976 0 0 1-.969-.983c0-.542.434-.982.97-.982zm4.844 0c.535 0 .969.44.969.982a.976.976 0 0 1-.969.983.976.976 0 0 1-.969-.983c0-.542.434-.982.969-.982z"/>
        </svg>
      ),
      color: 'bg-green-500 hover:bg-green-600',
      action: () => {
        // 微信分享逻辑
        alert('请使用浏览器分享功能分享到微信');
      },
    },
    {
      name: '微博',
      icon: (
        <svg className="w-5 h-5" viewBox="0 0 24 24" fill="currentColor">
          <path d="M10.098 20.323c-3.977.391-7.414-1.406-7.672-4.02-.259-2.609 2.759-5.047 6.74-5.441 3.979-.394 7.413 1.404 7.671 4.018.259 2.6-2.759 5.049-6.739 5.443zM9.05 17.219c-.384.616-1.208.884-1.829.602-.612-.279-.793-.991-.406-1.593.379-.595 1.176-.861 1.793-.601.622.263.82.972.442 1.592zm1.27-1.627c-.141.237-.449.353-.689.253-.236-.09-.313-.361-.177-.586.138-.227.436-.346.672-.24.239.09.315.36.194.573zm.176-2.719c-1.893-.493-4.033.45-4.857 2.118-.836 1.704-.026 3.591 1.886 4.21 1.983.64 4.318-.341 5.132-2.179.8-1.793-.201-3.642-2.161-4.149zm7.563-1.224c-.346-.105-.579-.18-.405-.649.375-1.018.415-1.896.008-2.521-.763-1.166-2.851-1.104-5.229-.033 0 0-.748.329-.557-.267.365-1.206.311-2.217-.259-2.8-1.291-1.32-4.727.052-7.672 3.065C2.157 10.784 1 13.063 1 15.025c0 3.758 4.822 6.052 9.537 6.052 6.185 0 10.301-3.592 10.301-6.446 0-1.727-1.457-2.706-2.779-3.182zm.231-4.852c-.357-.408-.884-.638-1.452-.638-.568 0-1.095.23-1.452.638l-3.018 3.515c-.357.408-.357.952 0 1.36.357.408.884.638 1.452.638.568 0 1.095-.23 1.452-.638l3.018-3.515c.357-.408.357-.952 0-1.36zm-1.21 9.176c-.357.408-.357.952 0 1.36.357.408.884.638 1.452.638.568 0 1.095-.23 1.452-.638l3.018-3.515c.357-.408.357-.952 0-1.36-.357-.408-.884-.638-1.452-.638-.568 0-1.095.23-1.452.638l-3.018 3.515z"/>
        </svg>
      ),
      color: 'bg-red-500 hover:bg-red-600',
      action: () => {
        const text = `查看${companyName}的企业调研报告`;
        window.open(`https://service.weibo.com/share/share.php?url=${encodeURIComponent(shareUrl)}&title=${encodeURIComponent(text)}`);
      },
    },
    {
      name: '复制链接',
      icon: copied ? Check : Copy,
      color: copied ? 'bg-green-500 hover:bg-green-600' : 'bg-blue-500 hover:bg-blue-600',
      action: handleCopyLink,
    },
    {
      name: '二维码',
      icon: QrCode,
      color: 'bg-purple-500 hover:bg-purple-600',
      action: () => setShowQR(true),
    },
  ];
  
  return (
    <div className="space-y-4">
      <div className="flex items-center gap-2 mb-4">
        <Share2 className="w-5 h-5 text-gray-500" />
        <h3 className="font-semibold text-gray-900">分享报告</h3>
      </div>
      
      {/* 分享按钮 */}
      <div className="grid grid-cols-4 gap-2">
        {shareOptions.map((option) => {
          const Icon = option.icon;
          return (
            <button
              key={option.name}
              onClick={option.action}
              className={`flex flex-col items-center gap-2 p-3 rounded-xl transition-colors ${option.color} text-white`}
            >
              {typeof Icon === 'function' ? (
                <Icon className="w-6 h-6" />
              ) : (
                Icon
              )}
              <span className="text-xs font-medium">{option.name}</span>
            </button>
          );
        })}
      </div>
      
      {/* 链接显示 */}
      <div className="flex items-center gap-2 p-3 bg-gray-50 rounded-lg">
        <Link className="w-4 h-4 text-gray-400 flex-shrink-0" />
        <input 
          type="text"
          value={shareUrl}
          readOnly
          className="flex-1 bg-transparent text-sm text-gray-600 outline-none"
        />
        <button
          onClick={handleCopyLink}
          className="text-blue-600 hover:text-blue-700 text-sm font-medium"
        >
          {copied ? '已复制' : '复制'}
        </button>
      </div>
      
      {/* 二维码弹窗 */}
      {showQR && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50">
          <div className="bg-white rounded-2xl p-6 max-w-sm w-full mx-4">
            <div className="flex items-center justify-between mb-4">
              <h4 className="text-lg font-semibold text-gray-900">扫码分享</h4>
              <button
                onClick={() => setShowQR(false)}
                className="w-8 h-8 flex items-center justify-center rounded-full hover:bg-gray-100"
              >
                <X className="w-5 h-5 text-gray-500" />
              </button>
            </div>
            
            <div className="flex flex-col items-center">
              <div className="p-4 bg-white rounded-xl border-2 border-gray-100">
                <QRCodeSVG 
                  value={shareUrl}
                  size={200}
                  level="M"
                  includeMargin={false}
                />
              </div>
              <p className="mt-4 text-sm text-gray-500 text-center">
                扫描二维码查看<br/>
                <span className="font-medium text-gray-900">{companyName}</span> 的调研报告
              </p>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
