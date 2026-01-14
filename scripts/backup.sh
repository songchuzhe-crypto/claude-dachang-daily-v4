#!/bin/bash
# 大厂日报 v4 - 备份脚本

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$SCRIPT_DIR"

BACKUP_DIR="${1:-$HOME/backup}"
DATE=$(date +%Y%m%d)

mkdir -p "$BACKUP_DIR"

echo "🏢 大厂日报 v4 - 备份"
echo "=========================="
echo "备份目录: $BACKUP_DIR"

# 备份public目录（包含所有报告）
BACKUP_FILE="$BACKUP_DIR/dachang-daily-$DATE.tar.gz"

tar -czf "$BACKUP_FILE" \
    public/ \
    config/ \
    .env \
    2>/dev/null

if [ $? -eq 0 ]; then
    SIZE=$(du -h "$BACKUP_FILE" | cut -f1)
    echo "✅ 备份成功: $BACKUP_FILE ($SIZE)"
else
    echo "❌ 备份失败"
    exit 1
fi

# 清理7天前的备份
find "$BACKUP_DIR" -name "dachang-daily-*.tar.gz" -mtime +7 -delete 2>/dev/null
echo "🗑️ 已清理7天前的旧备份"

echo "=========================="
