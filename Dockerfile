# Job Hunting Assistant - Docker 多阶段构建
# ==========================================
# 支持两种构建目标:
# - development: 开发环境，包含热重载和调试工具
# - production: 生产环境，优化性能和安全性
#
# 使用方法:
# 开发环境: docker build --target development -t job-hunting:dev .
# 生产环境: docker build --target production -t job-hunting:prod .
# ==========================================

# ==========================================
# 阶段 1: 基础镜像
# ==========================================
FROM python:3.11-slim as base

# 设置工作目录
WORKDIR /app

# 安装系统依赖
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    libpq-dev \
    libffi-dev \
    libssl-dev \
    curl \
    && rm -rf /var/lib/apt/lists/* \
    && apt-get clean

# 复制依赖文件
COPY requirements.txt .

# 安装 Python 依赖
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt

# ==========================================
# 阶段 2: 开发环境
# ==========================================
FROM base as development

# 安装开发依赖
RUN pip install --no-cache-dir \
    pytest \
    pytest-asyncio \
    black \
    isort \
    flake8 \
    mypy \
    ipython \
    jupyterlab

# 复制应用代码（开发环境通过 volume 挂载，这里预留）
COPY app/ ./app/
COPY examples/ ./examples/
COPY docs/ ./docs/

# 创建必要的目录
RUN mkdir -p logs data reports uploads temp

# 设置环境变量
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PYTHONPATH=/app
ENV APP_ENV=development

# 健康检查
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8000/api/v1/health || exit 1

# 暴露端口
EXPOSE 8000

# 开发模式启动命令（热重载）
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload", "--reload-dir", "/app/app"]

# ==========================================
# 阶段 3: 生产环境
# ==========================================
FROM python:3.11-slim as production

# 设置工作目录
WORKDIR /app

# 安装运行时依赖（最小化）
RUN apt-get update && apt-get install -y \
    libpq5 \
    curl \
    && rm -rf /var/lib/apt/lists/* \
    && apt-get clean

# 从 base 复制安装的依赖
COPY --from=base /usr/local/lib/python3.11/site-packages /usr/local/lib/python3.11/site-packages
COPY --from=base /usr/local/bin /usr/local/bin

# 复制应用代码
COPY app/ ./app/
COPY examples/ ./examples/
COPY docs/ ./docs/

# 创建必要的目录
RUN mkdir -p logs data reports uploads temp

# 设置环境变量
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PYTHONPATH=/app
ENV APP_ENV=production

# 非 root 用户运行（安全最佳实践）
RUN groupadd -r appgroup && useradd -r -g appgroup appuser \
    && chown -R appuser:appgroup /app

USER appuser

# 健康检查
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8000/api/v1/health || exit 1

# 暴露端口
EXPOSE 8000

# 生产模式启动命令（多 worker）
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "4"]
