-- PostgreSQL 数据库初始化脚本
-- Job Hunting Assistant 数据库表结构

-- 创建数据库（需要先手动创建）
-- CREATE DATABASE jobhunt WITH ENCODING='UTF8';

-- 企业基本信息表
CREATE TABLE IF NOT EXISTS companies (
    id SERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    unified_code VARCHAR(50),
    legal_person VARCHAR(100),
    registered_capital VARCHAR(100),
    status VARCHAR(50) DEFAULT '存续',
    address TEXT,
    company_type VARCHAR(100),
    industry VARCHAR(100),
    establishment_date DATE,
    overall_score INTEGER CHECK (overall_score >= 0 AND overall_score <= 100),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    last_crawled_at TIMESTAMP WITH TIME ZONE
);

-- 企业新闻表
CREATE TABLE IF NOT EXISTS company_news (
    id SERIAL PRIMARY KEY,
    company_id INTEGER REFERENCES companies(id) ON DELETE CASCADE,
    title VARCHAR(500) NOT NULL,
    content TEXT,
    source VARCHAR(100),
    sentiment VARCHAR(20) CHECK (sentiment IN ('positive', 'negative', 'neutral')),
    url TEXT,
    published_at TIMESTAMP WITH TIME ZONE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 企业评价表
CREATE TABLE IF NOT EXISTS company_reviews (
    id SERIAL PRIMARY KEY,
    company_id INTEGER REFERENCES companies(id) ON DELETE CASCADE,
    platform VARCHAR(100),
    rating INTEGER CHECK (rating >= 1 AND rating <= 5),
    content TEXT,
    position VARCHAR(200),
    location VARCHAR(200),
    helpful_count INTEGER DEFAULT 0,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 面试经验表
CREATE TABLE IF NOT EXISTS interview_experiences (
    id SERIAL PRIMARY KEY,
    company_id INTEGER REFERENCES companies(id) ON DELETE CASCADE,
    platform VARCHAR(100),
    position VARCHAR(200),
    interview_process TEXT,
    interview_questions TEXT,
    difficulty VARCHAR(50),
    result VARCHAR(50),
    helpful_count INTEGER DEFAULT 0,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 薪资信息表
CREATE TABLE IF NOT EXISTS company_salaries (
    id SERIAL PRIMARY KEY,
    company_id INTEGER REFERENCES companies(id) ON DELETE CASCADE,
    position VARCHAR(200),
    salary_min INTEGER,
    salary_max INTEGER,
    location VARCHAR(200),
    source VARCHAR(100),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 风险信息表
CREATE TABLE IF NOT EXISTS company_risks (
    id SERIAL PRIMARY KEY,
    company_id INTEGER REFERENCES companies(id) ON DELETE CASCADE,
    risk_type VARCHAR(100),
    severity VARCHAR(20) CHECK (severity IN ('low', 'medium', 'high')),
    description TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 收藏表
CREATE TABLE IF NOT EXISTS favorites (
    id SERIAL PRIMARY KEY,
    fingerprint VARCHAR(100) NOT NULL,
    company_id INTEGER REFERENCES companies(id) ON DELETE CASCADE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(fingerprint, company_id)
);

-- 浏览历史表
CREATE TABLE IF NOT EXISTS browsing_history (
    id SERIAL PRIMARY KEY,
    fingerprint VARCHAR(100) NOT NULL,
    company_id INTEGER REFERENCES companies(id) ON DELETE CASCADE,
    viewed_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 创建索引
CREATE INDEX IF NOT EXISTS idx_companies_name ON companies(name);
CREATE INDEX IF NOT EXISTS idx_companies_status ON companies(status);
CREATE INDEX IF NOT EXISTS idx_news_company_id ON company_news(company_id);
CREATE INDEX IF NOT EXISTS idx_reviews_company_id ON company_reviews(company_id);
CREATE INDEX IF NOT EXISTS idx_interviews_company_id ON interview_experiences(company_id);
CREATE INDEX IF NOT EXISTS idx_salaries_company_id ON company_salaries(company_id);
CREATE INDEX IF NOT EXISTS idx_risks_company_id ON company_risks(company_id);
CREATE INDEX IF NOT EXISTS idx_favorites_fingerprint ON favorites(fingerprint);
CREATE INDEX IF NOT EXISTS idx_favorites_company_id ON favorites(company_id);
CREATE INDEX IF NOT EXISTS idx_history_fingerprint ON browsing_history(fingerprint);
CREATE INDEX IF NOT EXISTS idx_history_viewed_at ON browsing_history(viewed_at DESC);

-- 更新时间戳触发器
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

CREATE TRIGGER update_companies_updated_at 
    BEFORE UPDATE ON companies 
    FOR EACH ROW 
    EXECUTE FUNCTION update_updated_at_column();

-- 插入测试数据（可选）
-- INSERT INTO companies (name, unified_code, legal_person, registered_capital, status, company_type, industry) 
-- VALUES ('阿里巴巴(中国)有限公司', '91330100799655058B', '张勇', '15000万美元', '存续', '有限责任公司', '互联网');
