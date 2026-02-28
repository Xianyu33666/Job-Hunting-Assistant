"use client";

import React from "react";
import { cn } from "@/lib/utils";

/**
 * 数据可信度标签类型
 */
export type DataBadgeLevel =
  | "verified"
  | "official"
  | "estimated"
  | "reference"
  | "outdated"
  | "unverified"
  | "conflict"
  | "suspicious";

/**
 * 数据徽章组件属性
 */
export interface DataBadgeProps {
  /** 可信度等级 */
  level: DataBadgeLevel;
  /** 数据来源 */
  source?: string;
  /** 样本量 */
  sampleSize?: number;
  /** 更新时间 */
  updateTime?: string;
  /** 是否显示提示 */
  showTooltip?: boolean;
  /** 尺寸 */
  size?: "sm" | "md" | "lg";
  /** 自定义样式类 */
  className?: string;
  /** 点击回调 */
  onClick?: () => void;
}

/**
 * 标签配置
 */
const BADGE_CONFIG: Record<
  DataBadgeLevel,
  {
    icon: string;
    text: string;
    description: string;
    bgColor: string;
    textColor: string;
    borderColor: string;
  }
> = {
  verified: {
    icon: "✓",
    text: "已验证",
    description: "多源数据一致，已通过验证",
    bgColor: "bg-green-50",
    textColor: "text-green-700",
    borderColor: "border-green-200",
  },
  official: {
    icon: "★",
    text: "官方数据",
    description: "来自官方权威数据源",
    bgColor: "bg-blue-50",
    textColor: "text-blue-700",
    borderColor: "border-blue-200",
  },
  estimated: {
    icon: "~",
    text: "估算值",
    description: "基于样本数据估算，仅供参考",
    bgColor: "bg-amber-50",
    textColor: "text-amber-700",
    borderColor: "border-amber-200",
  },
  reference: {
    icon: "?",
    text: "参考信息",
    description: "来自非官方来源，仅供参考",
    bgColor: "bg-gray-50",
    textColor: "text-gray-600",
    borderColor: "border-gray-200",
  },
  outdated: {
    icon: "!",
    text: "可能过期",
    description: "数据发布时间较久，可能已过时",
    bgColor: "bg-orange-50",
    textColor: "text-orange-700",
    borderColor: "border-orange-200",
  },
  unverified: {
    icon: "⚠",
    text: "待验证",
    description: "单源数据，未经交叉验证",
    bgColor: "bg-yellow-50",
    textColor: "text-yellow-700",
    borderColor: "border-yellow-200",
  },
  conflict: {
    icon: "⚡",
    text: "数据冲突",
    description: "多源数据存在冲突，需人工核实",
    bgColor: "bg-red-50",
    textColor: "text-red-700",
    borderColor: "border-red-200",
  },
  suspicious: {
    icon: "⚠",
    text: "可疑数据",
    description: "检测到异常，数据可能不可靠",
    bgColor: "bg-red-100",
    textColor: "text-red-800",
    borderColor: "border-red-300",
  },
};

/**
 * 尺寸配置
 */
const SIZE_CONFIG = {
  sm: {
    container: "px-1.5 py-0.5 text-xs gap-1",
    icon: "text-xs",
  },
  md: {
    container: "px-2 py-1 text-sm gap-1.5",
    icon: "text-sm",
  },
  lg: {
    container: "px-3 py-1.5 text-base gap-2",
    icon: "text-base",
  },
};

/**
 * 格式化时间显示
 */
function formatTime(timeStr?: string): string {
  if (!timeStr) return "未知";
  
  try {
    const date = new Date(timeStr);
    const now = new Date();
    const diffDays = Math.floor((now.getTime() - date.getTime()) / (1000 * 60 * 60 * 24));
    
    if (diffDays < 1) return "今天";
    if (diffDays < 7) return `${diffDays}天前`;
    if (diffDays < 30) return `${Math.floor(diffDays / 7)}周前`;
    if (diffDays < 365) return `${Math.floor(diffDays / 30)}个月前`;
    return `${Math.floor(diffDays / 365)}年前`;
  } catch {
    return timeStr;
  }
}

/**
 * 数据可信度徽章组件
 * 
 * 使用示例:
 * ```tsx
 * <DataBadge 
 *   level="verified" 
 *   source="爱企查/天眼查" 
 *   updateTime="2024-01-15"
 * />
 * // 显示: ✓ 已验证 (来源: 爱企查/天眼查 | 更新: 2个月前)
 * ```
 */
export function DataBadge({
  level,
  source,
  sampleSize,
  updateTime,
  showTooltip = true,
  size = "md",
  className,
  onClick,
}: DataBadgeProps) {
  const config = BADGE_CONFIG[level];
  const sizeConfig = SIZE_CONFIG[size];

  const tooltipContent = [
    config.description,
    source && `来源: ${source}`,
    sampleSize !== undefined && `样本量: ${sampleSize}`,
    updateTime && `更新: ${formatTime(updateTime)}`,
  ]
    .filter(Boolean)
    .join(" | ");

  const Container = onClick ? "button" : "span";

  return (
    <Container
      className={cn(
        "inline-flex items-center rounded-md border font-medium transition-colors",
        config.bgColor,
        config.textColor,
        config.borderColor,
        sizeConfig.container,
        onClick && "cursor-pointer hover:opacity-80 active:scale-95",
        className
      )}
      onClick={onClick}
      title={showTooltip ? tooltipContent : undefined}
    >
      <span className={cn("font-bold", sizeConfig.icon)}>{config.icon}</span>
      <span>{config.text}</span>
      
      {/* 来源信息（大尺寸时显示） */}
      {size === "lg" && source && (
        <span className="opacity-75 ml-1">
          ({source})
        </span>
      )}
    </Container>
  );
}

/**
 * 带详细信息的扩展徽章组件
 */
export interface DataBadgeExtendedProps extends DataBadgeProps {
  /** 置信度分数 (0-1) */
  confidence?: number;
  /** 冲突详情 */
  conflictDetails?: string[];
  /** 异常详情 */
  anomalyDetails?: string[];
}

export function DataBadgeExtended({
  level,
  confidence,
  conflictDetails,
  anomalyDetails,
  ...baseProps
}: DataBadgeExtendedProps) {
  const [showDetails, setShowDetails] = React.useState(false);

  const needsDetails =
    (level === "conflict" && conflictDetails?.length) ||
    (level === "suspicious" && anomalyDetails?.length) ||
    (confidence !== undefined && confidence < 0.6);

  return (
    <div className="inline-flex flex-col gap-1">
      <DataBadge
        level={level}
        {...baseProps}
        onClick={needsDetails ? () => setShowDetails(!showDetails) : undefined}
      />
      
      {/* 详细信息展开 */}
      {showDetails && needsDetails && (
        <div className="mt-2 p-3 bg-gray-50 rounded-md text-sm border border-gray-200">
          {confidence !== undefined && (
            <div className="mb-2">
              <span className="text-gray-500">置信度: </span>
              <span
                className={cn(
                  "font-medium",
                  confidence >= 0.8
                    ? "text-green-600"
                    : confidence >= 0.6
                    ? "text-yellow-600"
                    : "text-red-600"
                )}
              >
                {Math.round(confidence * 100)}%
              </span>
            </div>
          )}
          
          {conflictDetails && conflictDetails.length > 0 && (
            <div className="mb-2">
              <span className="text-gray-500">冲突项:</span>
              <ul className="mt-1 ml-4 list-disc text-red-600">
                {conflictDetails.map((detail, idx) => (
                  <li key={idx}>{detail}</li>
                ))}
              </ul>
            </div>
          )}
          
          {anomalyDetails && anomalyDetails.length > 0 && (
            <div>
              <span className="text-gray-500">检测到的问题:</span>
              <ul className="mt-1 ml-4 list-disc text-orange-600">
                {anomalyDetails.map((detail, idx) => (
                  <li key={idx}>{detail}</li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

/**
 * 数据来源标签组组件
 * 用于显示多个数据来源
 */
export interface DataSourceGroupProps {
  /** 数据源列表 */
  sources: Array<{
    name: string;
    level: DataBadgeLevel;
    updateTime?: string;
  }>;
  /** 最大显示数量 */
  maxDisplay?: number;
  /** 尺寸 */
  size?: "sm" | "md" | "lg";
}

export function DataSourceGroup({
  sources,
  maxDisplay = 3,
  size = "sm",
}: DataSourceGroupProps) {
  const displaySources = sources.slice(0, maxDisplay);
  const remaining = sources.length - maxDisplay;

  return (
    <div className="flex flex-wrap items-center gap-1.5">
      {displaySources.map((source, idx) => (
        <DataBadge
          key={idx}
          level={source.level}
          source={source.name}
          updateTime={source.updateTime}
          size={size}
        />
      ))}
      {remaining > 0 && (
        <span className="text-xs text-gray-400">
          +{remaining}个来源
        </span>
      )}
    </div>
  );
}

export default DataBadge;
