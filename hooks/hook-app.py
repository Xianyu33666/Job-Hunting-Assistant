
from PyInstaller.utils.hooks import collect_all, collect_submodules

# 收集所有必要的子模块
datas = []
binaries = []
hiddenimports = []

# FastAPI/Uvicorn
hiddenimports += [
    'uvicorn.logging',
    'uvicorn.loops',
    'uvicorn.loops.auto',
    'uvicorn.protocols',
    'uvicorn.protocols.http',
    'uvicorn.protocols.http.auto',
    'uvicorn.protocols.websockets',
    'uvicorn.protocols.websockets.auto',
    'uvicorn.lifespan',
    'uvicorn.lifespan.on',
]

# SQLAlchemy
hiddenimports += [
    'sqlalchemy.ext.asyncio',
    'sqlalchemy.dialects.postgresql',
    'sqlalchemy.dialects.sqlite',
]

# LangChain
hiddenimports += [
    'langchain_community',
    'langchain_openai',
    'langchain_anthropic',
]

# 收集数据文件
try:
    tmp_ret = collect_all('fastapi')
    datas += tmp_ret[0]
    binaries += tmp_ret[1]
    hiddenimports += tmp_ret[2]
except:
    pass
