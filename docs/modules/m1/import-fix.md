# 导入路径问题修复说明

## 问题描述

当直接运行 `graphs/base_graph.py` 时，出现以下错误：

```
ModuleNotFoundError: No module named 'graphs'
ModuleNotFoundError: No module named 'configs'
```

## 根本原因

Python 的模块导入机制依赖于 `sys.path`。当直接运行 `graphs/base_graph.py` 时：

1. Python 将 `graphs/` 目录添加到 `sys.path`
2. 但 `graphs/base_graph.py` 中使用了 `from graphs.state import ...`
3. Python 在 `sys.path` 中查找 `graphs` 模块，但找不到
4. 同样的问题也出现在 `from configs.config import ...`

## 解决方案

在导入模块之前，将项目根目录添加到 `sys.path`：

```python
import sys
from pathlib import Path

# Add project root to Python path
project_root = Path(__file__).parent.parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

# 现在可以正常导入了
from graphs.state import NL2SQLState
from configs.config import config
```

## 路径计算

### graphs/base_graph.py

```python
# 文件路径: /workspace/graphs/base_graph.py
# __file__ = /workspace/graphs/base_graph.py
# Path(__file__).parent = /workspace/graphs
# Path(__file__).parent.parent = /workspace  # 项目根目录
```

### graphs/nodes/generate_sql.py

```python
# 文件路径: /workspace/graphs/nodes/generate_sql.py
# __file__ = /workspace/graphs/nodes/generate_sql.py
# Path(__file__).parent = /workspace/graphs/nodes
# Path(__file__).parent.parent = /workspace/graphs
# Path(__file__).parent.parent.parent = /workspace  # 项目根目录
```

## 修复的文件

### 1. graphs/base_graph.py

**修复前**：
```python
import sys
import os
from langgraph.graph import StateGraph, END

try:
    from graphs.state import NL2SQLState
    from graphs.nodes import generate_sql_node
except ImportError:
    from state import NL2SQLState
    from nodes.generate_sql import generate_sql_node
```

**修复后**：
```python
import sys
import os
from pathlib import Path

# Add project root to Python path
project_root = Path(__file__).parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from langgraph.graph import StateGraph, END

try:
    from graphs.state import NL2SQLState
    from graphs.nodes import generate_sql_node
except ImportError:
    from state import NL2SQLState
    from nodes.generate_sql import generate_sql_node
```

### 2. graphs/nodes/generate_sql.py

**修复前**：
```python
import json
import re
from pathlib import Path
from typing import Dict, Any

try:
    from graphs.state import NL2SQLState
except ImportError:
    from state import NL2SQLState

from configs.config import config
```

**修复后**：
```python
import sys
from pathlib import Path

# Add project root to Python path
project_root = Path(__file__).parent.parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

import json
import re
from typing import Dict, Any

try:
    from graphs.state import NL2SQLState
except ImportError:
    from state import NL2SQLState

from configs.config import config
```

## 验证修复

运行以下命令验证修复：

```bash
# 测试导入路径
python test_import_fix.py

# 直接运行 base_graph
python graphs/base_graph.py

# 运行验收测试
python tests/test_m1_acceptance.py
```

## 其他解决方案

### 方案 1: 使用 PYTHONPATH 环境变量

```bash
export PYTHONPATH=/workspace:$PYTHONPATH
python graphs/base_graph.py
```

### 方案 2: 使用 -m 参数运行

```bash
cd /workspace
python -m graphs.base_graph
```

### 方案 3: 安装为开发包

```bash
cd /workspace
pip install -e .
python -m graphs.base_graph
```

**推荐使用方案 1（代码修复）**，因为：
- 不依赖外部配置
- 适用于所有运行环境
- 不需要额外的安装步骤

## 技术细节

### sys.path 工作原理

`sys.path` 是 Python 搜索模块的路径列表：

```python
import sys
print(sys.path)
# 输出:
# [
#   '',  # 当前目录
#   '/usr/lib/python311.zip',
#   '/usr/lib/python3.11',
#   ...
# ]
```

当执行 `import graphs.state` 时，Python 会：
1. 遍历 `sys.path` 中的每个路径
2. 在每个路径下查找 `graphs/` 目录
3. 在 `graphs/` 目录下查找 `state.py` 文件
4. 如果找到，加载模块；否则抛出 `ModuleNotFoundError`

### 为什么需要添加项目根目录

```
/workspace/              # 项目根目录
├── graphs/
│   ├── state.py
│   ├── base_graph.py
│   └── nodes/
│       └── generate_sql.py
├── configs/
│   └── config.py
└── prompts/
    └── nl2sql.txt
```

当运行 `python graphs/base_graph.py` 时：
- Python 将 `/workspace/graphs/` 添加到 `sys.path`
- 但 `graphs.base_graph.py` 需要导入 `graphs.state`
- Python 在 `/workspace/graphs/` 下找不到 `graphs/` 目录
- 需要将 `/workspace/` 添加到 `sys.path`

## 总结

通过在导入前添加项目根目录到 `sys.path`，解决了模块导入问题。这是一个常见的 Python 项目结构问题，正确的做法是：

1. 在每个可能被直接运行的模块中添加路径修复
2. 使用 `Path(__file__).parent.parent` 计算项目根目录
3. 检查路径是否已存在，避免重复添加

修复后，可以正常运行：
- `python graphs/base_graph.py`
- `python tests/test_m1_acceptance.py`
- `python graphs/nodes/generate_sql.py`
