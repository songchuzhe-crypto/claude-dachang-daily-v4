#!/bin/bash
# 大厂日报 v4 - 启动脚本

set -e

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

info() { echo -e "${BLUE}[INFO]${NC} $1"; }
success() { echo -e "${GREEN}[OK]${NC} $1"; }
warning() { echo -e "${YELLOW}[WARN]${NC} $1"; }
error() { echo -e "${RED}[ERROR]${NC} $1"; }

show_help() {
    echo "
🏢 大厂日报 v4 - 完整版

用法: ./run.sh [命令] [选项]

命令:
    setup       首次安装配置
    run         运行生成
    test        测试API连接
    serve       启动本地预览服务器
    help        显示帮助

选项:
    --date DATE       指定日期 (YYYY-MM-DD)
    --max-events N    最大事件数量 (默认10)
    --skip-hot        跳过热搜采集
    --skip-images     跳过封面图生成
    --output-dir DIR  输出目录 (默认public)

示例:
    ./run.sh setup                    # 首次安装
    ./run.sh run                      # 运行（最新日期）
    ./run.sh run --date 2026-01-12    # 指定日期
    ./run.sh run --max-events 5       # 限制事件数
    ./run.sh run --skip-images        # 跳过图片生成（更快）
    ./run.sh serve                    # 启动预览服务器
"
}

check_python() {
    if command -v python3 &> /dev/null; then
        PYTHON=python3
    else
        error "未找到Python3"
        exit 1
    fi
    info "Python: $($PYTHON --version)"
}

check_venv() {
    if [ -d "venv" ]; then
        source venv/bin/activate
        success "虚拟环境已激活"
    else
        warning "创建虚拟环境..."
        $PYTHON -m venv venv
        source venv/bin/activate
        success "虚拟环境已创建"
    fi
}

cmd_setup() {
    info "🚀 安装 大厂日报 v4..."
    
    check_python
    check_venv
    
    info "安装依赖..."
    pip install -r requirements.txt -q
    
    mkdir -p public/reports public/images logs
    
    if [ ! -f ".env" ]; then
        if [ -f ".env.example" ]; then
            cp .env.example .env
            warning "已从 .env.example 创建 .env 文件"
            warning "请编辑 .env 填入 GOOGLE_API_KEY"
        else
            cat > .env << 'EOF'
# 大厂日报 v4 配置

# Google Gemini API Key（必需）
GOOGLE_API_KEY=你的API密钥

# 代理配置（如果需要）
# HTTP_PROXY=http://127.0.0.1:7890
# HTTPS_PROXY=http://127.0.0.1:7890
EOF
            warning "请编辑 .env 文件，填入 GOOGLE_API_KEY"
        fi
    else
        success ".env 文件已存在"
    fi
    
    success "安装完成！"
    echo ""
    echo "下一步："
    echo "  1. 编辑 .env 填入 Gemini API Key"
    echo "  2. 运行 ./run.sh test 测试连接"
    echo "  3. 运行 ./run.sh run 生成日报"
}

cmd_run() {
    check_venv
    info "🏃 运行大厂日报 v4..."
    
    # 确保PYTHONPATH包含当前目录
    export PYTHONPATH="$SCRIPT_DIR:$PYTHONPATH"
    
    $PYTHON src/main.py "$@"
}

cmd_test() {
    check_venv
    info "🧪 测试API连接..."
    
    $PYTHON -c "
import os
from dotenv import load_dotenv
load_dotenv()

api_key = os.getenv('GOOGLE_API_KEY', '')
if not api_key or api_key == '你的API密钥':
    print('❌ 请先在 .env 中配置 GOOGLE_API_KEY')
    exit(1)

# 测试新SDK
try:
    from google import genai
    client = genai.Client(api_key=api_key)
    
    # 测试 Gemini 3 Flash Preview
    response = client.models.generate_content(
        model='gemini-3-flash-preview',
        contents='说：你好，大厂日报v4！'
    )
    print('✅ Gemini 3 Flash Preview 连接成功!')
    print(f'   响应: {response.text}')
    
    # 测试 Gemini 3 Pro Image Preview
    print('')
    print('📸 测试图像模型 (gemini-3-pro-image-preview)...')
    print('   (图像模型已配置，将在运行时使用)')
    
except ImportError:
    # 降级到旧SDK
    import google.generativeai as genai
    genai.configure(api_key=api_key)
    model = genai.GenerativeModel('gemini-2.0-flash')
    response = model.generate_content('说：你好，大厂日报v4！')
    print('✅ google-generativeai SDK 连接成功!')
    print(f'   响应: {response.text}')
except Exception as e:
    print(f'❌ API连接失败: {e}')
    exit(1)
"
}

cmd_serve() {
    check_venv
    info "🌐 启动本地预览服务器..."
    
    cd public
    $PYTHON -m http.server 8080
}

main() {
    case "${1:-help}" in
        setup)
            cmd_setup
            ;;
        run)
            shift
            cmd_run "$@"
            ;;
        test)
            cmd_test
            ;;
        serve)
            cmd_serve
            ;;
        help|--help|-h)
            show_help
            ;;
        *)
            error "未知命令: $1"
            show_help
            exit 1
            ;;
    esac
}

main "$@"
