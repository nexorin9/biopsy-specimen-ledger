"""使 src/ 可作为 python -m src 直接运行，运行 CLI 入口。"""
import sys
from pathlib import Path

if __name__ == "__main__":
    # 添加项目根目录到路径，以便导入 cli 模块
    project_root = Path(__file__).parent.parent
    sys.path.insert(0, str(project_root))
    from cli import cli
    cli()