#!/bin/bash
# 大厂日报 v4 - 健康检查脚本

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$SCRIPT_DIR"

echo "🏢 大厂日报 v4 - 健康检查"
echo "=========================="

# 检查最新报告日期
if [ -f "public/manifest.json" ]; then
    LATEST_DATE=$(python3 -c "
import json
with open('public/manifest.json') as f:
    data = json.load(f)
reports = data.get('reports', [])
print(reports[0]['date'] if reports else 'none')
" 2>/dev/null)
else
    LATEST_DATE="none"
fi

TODAY=$(date +%Y-%m-%d)

echo ""
echo "📅 日期检查:"
echo "   今天: $TODAY"
echo "   最新报告: $LATEST_DATE"

if [ "$LATEST_DATE" == "$TODAY" ]; then
    echo -e "   ${GREEN}✅ 今日报告已生成${NC}"
else
    echo -e "   ${YELLOW}⚠️ 今日报告未生成${NC}"
fi

# 检查磁盘空间
echo ""
echo "💾 磁盘空间:"
df -h "$SCRIPT_DIR" | tail -1 | awk '{print "   使用: "$3" / "$2" ("$5")"}'

# 检查报告数量
if [ -f "public/manifest.json" ]; then
    REPORT_COUNT=$(python3 -c "
import json
with open('public/manifest.json') as f:
    print(len(json.load(f).get('reports', [])))
" 2>/dev/null)
    echo ""
    echo "📊 报告统计:"
    echo "   总报告数: $REPORT_COUNT"
fi

# 检查日志
echo ""
echo "📝 最近日志:"
if [ -d "logs" ]; then
    LATEST_LOG=$(ls -t logs/*.log 2>/dev/null | head -1)
    if [ -n "$LATEST_LOG" ]; then
        echo "   文件: $LATEST_LOG"
        echo "   最后10行:"
        tail -5 "$LATEST_LOG" | sed 's/^/   /'
    else
        echo "   暂无日志"
    fi
else
    echo "   logs目录不存在"
fi

echo ""
echo "=========================="
echo "检查完成"
