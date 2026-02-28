'use client';

import React, { useEffect, useState } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { cn } from '@/lib/utils';

interface MarkdownRendererProps {
  content: string;
  className?: string;
}

/**
 * 生成标题 slug
 */
function generateSlug(text: React.ReactNode): string {
  if (typeof text === 'string') {
    return text
      .toLowerCase()
      .replace(/[^\w\u4e00-\u9fa5]+/g, '-')
      .replace(/^-+|-+$/g, '');
  }
  return '';
}

/**
 * 移除 Markdown 内容中自带的目录部分
 */
function removeBuiltinToc(content: string): string {
  let cleaned = content;

  // 方式1: 匹配从 "## 📋 目录" 或 "## 目录" 开始到下一个 ## 标题之前的内容
  // 包括表格形式、列表形式、链接形式的目录
  const patterns = [
    // 匹配目录标题行及其后面的内容直到下一个同级标题
    /^#{1,2}\s*[\📋]?\s*目[录表]\s*[\n\r]+[\s\S]*?(?=\n#{1,2}\s|\n\n## |\n$)/gm,
    // 匹配表格形式的目录
    /\|[\s\S]*?目[录表][\s\S]*?\|[\s\S]*?(?=\n#{1,2}\s|\n\n## )/gm,
    // 匹配链接形式的目录 [1. xxx](#xxx)
    /^\d+\.\s+\[[^\]]+\]\([^\)]+\)[\s\S]*?(?=^\d+\.|\n#{1,2}\s)/gm,
  ];

  for (const pattern of patterns) {
    cleaned = cleaned.replace(pattern, '');
  }

  // 清理多余的空行
  cleaned = cleaned.replace(/\n{3,}/g, '\n\n');
  cleaned = cleaned.replace(/^\n+/m, '');

  return cleaned;
}

/**
 * 美观的 Markdown 渲染组件
 */
export function MarkdownRenderer({ content, className }: MarkdownRendererProps) {
  const [toc, setToc] = useState<{ id: string; text: string; level: number }[]>([]);

  // 移除自带的目录
  const processedContent = removeBuiltinToc(content);

  // 解析目录
  useEffect(() => {
    const headingRegex = /^(#{1,4})\s+(.+)$/gm;
    const headings: { id: string; text: string; level: number }[] = [];
    let match;

    while ((match = headingRegex.exec(processedContent)) !== null) {
      const level = match[1].length;
      const text = match[2].trim();
      const id = generateSlug(text);
      headings.push({ id, text, level });
    }

    setToc(headings);
  }, [processedContent]);

  // 处理目录点击
  const handleTocClick = (e: React.MouseEvent<HTMLAnchorElement>, id: string) => {
    e.preventDefault();
    const element = document.getElementById(id);
    if (element) {
      element.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
  };

  return (
    <div className={cn('markdown-content', className)}>
      {/* 目录 - 仅在有多个标题时显示 */}
      {toc.length > 1 && (
        <div className="mb-6 p-4 bg-gray-50 rounded-lg border border-gray-200">
          <h4 className="text-sm font-semibold text-gray-700 mb-3 flex items-center gap-2">
            <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 6h16M4 12h16M4 18h7" />
            </svg>
            目录
          </h4>
          <ul className="space-y-1 text-sm">
            {toc.map((item, index) => (
              <li
                key={index}
                style={{ paddingLeft: `${(item.level - 1) * 12}px` }}
              >
                <a
                  href={`#${item.id}`}
                  onClick={(e) => handleTocClick(e, item.id)}
                  className="text-blue-600 hover:text-blue-800 hover:underline block py-1 transition-colors"
                >
                  {item.text}
                </a>
              </li>
            ))}
          </ul>
        </div>
      )}

      <ReactMarkdown
        remarkPlugins={[remarkGfm]}
        components={{
          // 标题样式 - 添加 id 以支持跳转
          h1: ({ children }) => {
            const text = Array.isArray(children) ? children.join('') : String(children);
            const id = generateSlug(text);
            return (
              <h1
                id={id}
                className="text-2xl font-bold text-gray-900 mt-6 mb-4 pb-2 border-b border-gray-200 scroll-mt-20"
              >
                {children}
              </h1>
            );
          },
          h2: ({ children }) => {
            const text = Array.isArray(children) ? children.join('') : String(children);
            const id = generateSlug(text);
            return (
              <h2
                id={id}
                className="text-xl font-semibold text-gray-900 mt-5 mb-3 flex items-center gap-2 scroll-mt-20"
              >
                {children}
              </h2>
            );
          },
          h3: ({ children }) => {
            const text = Array.isArray(children) ? children.join('') : String(children);
            const id = generateSlug(text);
            return (
              <h3
                id={id}
                className="text-lg font-semibold text-gray-800 mt-4 mb-2 scroll-mt-20"
              >
                {children}
              </h3>
            );
          },
          h4: ({ children }) => {
            const text = Array.isArray(children) ? children.join('') : String(children);
            const id = generateSlug(text);
            return (
              <h4
                id={id}
                className="text-base font-medium text-gray-800 mt-3 mb-2 scroll-mt-20"
              >
                {children}
              </h4>
            );
          },
          // 段落样式
          p: ({ children }) => (
            <p className="text-gray-700 leading-relaxed mb-4">
              {children}
            </p>
          ),
          // 列表样式
          ul: ({ children }) => (
            <ul className="list-disc list-inside space-y-1 mb-4 text-gray-700">
              {children}
            </ul>
          ),
          ol: ({ children }) => (
            <ol className="list-decimal list-inside space-y-1 mb-4 text-gray-700">
              {children}
            </ol>
          ),
          li: ({ children }) => (
            <li className="text-gray-700">{children}</li>
          ),
          // 强调样式
          strong: ({ children }) => (
            <strong className="font-semibold text-gray-900">{children}</strong>
          ),
          em: ({ children }) => (
            <em className="italic text-gray-700">{children}</em>
          ),
          // 代码样式
          code: ({ className, children, ...props }) => {
            const match = /language-(\w+)/.exec(className || '');
            const isInline = !match;

            if (isInline) {
              return (
                <code className="px-1.5 py-0.5 bg-gray-100 text-gray-800 rounded text-sm font-mono" {...props}>
                  {children}
                </code>
              );
            }

            return (
              <code className={cn('block p-4 bg-gray-900 text-gray-100 rounded-lg overflow-x-auto text-sm font-mono', className)} {...props}>
                {children}
              </code>
            );
          },
          // 表格样式
          table: ({ children }) => (
            <div className="overflow-x-auto mb-4">
              <table className="min-w-full border border-gray-200 rounded-lg overflow-hidden">
                {children}
              </table>
            </div>
          ),
          thead: ({ children }) => (
            <thead className="bg-gray-50">
              {children}
            </thead>
          ),
          th: ({ children }) => (
            <th className="px-4 py-3 text-left text-sm font-semibold text-gray-900 border-b border-gray-200">
              {children}
            </th>
          ),
          td: ({ children }) => (
            <td className="px-4 py-3 text-sm text-gray-700 border-b border-gray-100">
              {children}
            </td>
          ),
          // 引用样式
          blockquote: ({ children }) => (
            <blockquote className="border-l-4 border-blue-400 pl-4 py-2 my-4 bg-blue-50 rounded-r-lg">
              <div className="text-gray-700">{children}</div>
            </blockquote>
          ),
          // 分割线
          hr: () => <hr className="my-6 border-gray-200" />,
          // 链接样式 - 修复内部链接跳转
          a: ({ children, href }) => {
            const isInternal = href?.startsWith('#');

            if (isInternal) {
              const id = href.slice(1);
              return (
                <a
                  href={href}
                  onClick={(e) => handleTocClick(e, id)}
                  className="text-blue-600 hover:text-blue-800 hover:underline"
                >
                  {children}
                </a>
              );
            }

            return (
              <a
                href={href}
                target="_blank"
                rel="noopener noreferrer"
                className="text-blue-600 hover:text-blue-800 hover:underline"
              >
                {children}
              </a>
            );
          },
        }}
      >
        {processedContent}
      </ReactMarkdown>
    </div>
  );
}

export default MarkdownRenderer;
