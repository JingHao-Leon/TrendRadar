"""支持 python -m trendradar 直接运行。"""

from trendradar.cli import main

if __name__ == "__main__":
    import sys
    sys.exit(main())
