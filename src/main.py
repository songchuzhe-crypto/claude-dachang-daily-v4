#!/usr/bin/env python3
"""
大厂日报 v4 - 完整版
整合 NewsBot + 微博/X热搜 + 大厂过滤 + 事件聚类 + 矩阵输出 + 静态站点

流程：
1. 采集 NewsBot 日报作为事实层
2. 采集微博/X热搜作为热度信号
3. 大厂白名单过滤（只保留中国互联网大厂）
4. 事件聚类去重 + 热度加权排序
5. 矩阵内容生成（多账号风格）
6. 静态站点输出（可部署）
"""

import os
import sys
import asyncio
import argparse
from pathlib import Path
from datetime import datetime

# 加载环境变量
from dotenv import load_dotenv
load_dotenv()

from loguru import logger

# 配置日志
logger.remove()
logger.add(sys.stderr, level="INFO", format="<green>{time:HH:mm:ss}</green> | <level>{message}</level>")
logger.add("logs/v4_{time:YYYY-MM-DD}.log", rotation="1 day", retention="7 days", level="DEBUG")


class DachangDailyV4:
    """大厂日报 v4 主程序"""
    
    def __init__(self, config_dir: str = "config", output_dir: str = "public"):
        self.config_dir = Path(config_dir)
        self.output_dir = Path(output_dir)
        
        # 延迟导入（避免import错误）
        from src.collectors.newsbot import NewsBotCollector
        from src.collectors.hot_signals import HotSignalCollector
        from src.processors.dachang_filter import DachangFilter
        from src.processors.event_cluster import EventClusterer
        from src.generators.content import ContentGenerator
        from src.generators.image import ImageGenerator
        from src.exporters.site import SiteGenerator
        
        # 初始化组件
        self.newsbot = NewsBotCollector()
        self.dachang_filter = DachangFilter(str(self.config_dir / "whitelist.yaml"))
        self.hot_collector = HotSignalCollector(self.dachang_filter.get_all_keywords())
        self.clusterer = EventClusterer(similarity_threshold=0.5)
        self.content_gen = ContentGenerator(str(self.config_dir / "personas.yaml"))
        self.image_gen = ImageGenerator(str(self.output_dir / "images"))
        self.site_gen = SiteGenerator(str(self.output_dir))
        
        logger.info("✅ 大厂日报 v4 初始化完成")
    
    async def run(self,
                  date: str = None,
                  max_events: int = 10,
                  posts_per_event: int = 2,
                  skip_hot: bool = False,
                  skip_images: bool = False) -> dict:
        """
        运行主流程
        
        Args:
            date: 指定日期，默认今天
            max_events: 最大事件数量
            posts_per_event: 每个事件生成几种风格
            skip_hot: 是否跳过热搜采集
            
        Returns:
            生成结果
        """
        
        logger.info("=" * 60)
        logger.info("🏢 大厂日报 v4 启动")
        logger.info("=" * 60)
        
        # 1. 采集 NewsBot
        logger.info("📡 步骤1: 采集NewsBot日报...")
        newsbot_data = await self.newsbot.collect(date)
        
        if not newsbot_data.get('items'):
            logger.error("❌ NewsBot采集失败，无数据")
            return {'success': False, 'error': 'NewsBot采集失败'}
        
        report_date = newsbot_data.get('date', datetime.now().strftime('%Y-%m-%d'))
        all_items = newsbot_data['items']
        logger.info(f"   获取到 {len(all_items)} 条新闻")
        
        # 2. 采集热搜信号
        hot_keywords = {}
        if not skip_hot:
            logger.info("🔥 步骤2: 采集热搜信号...")
            hot_signals = await self.hot_collector.collect()
            hot_keywords = self.hot_collector.get_hot_keywords(hot_signals)
            logger.info(f"   匹配到 {len(hot_keywords)} 个热门关键词")
        else:
            logger.info("⏭️ 步骤2: 跳过热搜采集")
        
        # 3. 大厂过滤
        logger.info("🎯 步骤3: 大厂白名单过滤...")
        filtered_items = self.dachang_filter.filter(all_items)
        
        if not filtered_items:
            logger.warning("⚠️ 过滤后无大厂相关新闻")
            # 降级：使用原始新闻
            filtered_items = all_items[:max_events]
            for item in filtered_items:
                item['matched_companies'] = []
                item['matched_people'] = []
                item['matched_topics'] = []
                item['primary_company'] = ''
        
        # 4. 添加热度分数
        if hot_keywords:
            logger.info("📊 步骤4: 计算热度分数...")
            filtered_items = self.clusterer.add_heat_scores(filtered_items, hot_keywords)
        
        # 5. 事件聚类
        logger.info("📦 步骤5: 事件聚类去重...")
        events = self.clusterer.cluster(filtered_items)
        
        # 限制数量
        events = events[:max_events]
        logger.info(f"   得到 {len(events)} 个事件")
        
        # 6. 生成内容
        logger.info("✍️ 步骤6: 生成小红书内容...")
        all_posts = []
        
        for i, event in enumerate(events, 1):
            logger.info(f"   [{i}/{len(events)}] {event.get('title', '')[:30]}...")
            
            posts = await self.content_gen.generate_matrix(event)
            all_posts.extend(posts)
            
            # 避免请求过快
            await asyncio.sleep(1)
        
        logger.info(f"   共生成 {len(all_posts)} 篇文案")
        
        # 7. 生成封面图（可选）
        if not skip_images:
            logger.info("🎨 步骤7: 生成封面图...")
            
            # 按事件ID组织帖子
            posts_by_event = {}
            for post in all_posts:
                eid = post.get('event_id', '')
                if eid not in posts_by_event:
                    posts_by_event[eid] = []
                posts_by_event[eid].append(post)
            
            image_count = 0
            for event in events:
                event_id = event.get('id', '')
                posts = posts_by_event.get(event_id, [])
                post = posts[0] if posts else None
                
                image_path = self.image_gen.generate(event, post)
                if image_path:
                    # 将图片路径添加到事件和帖子
                    event['cover_image'] = image_path
                    for p in posts:
                        p['cover_image'] = image_path
                    image_count += 1
                
                # 避免请求过快
                await asyncio.sleep(2)
            
            logger.info(f"   生成 {image_count} 张封面图")
        else:
            logger.info("⏭️ 步骤7: 跳过封面图生成")
        
        # 8. 生成静态站点
        logger.info("📄 步骤8: 生成静态站点...")
        metadata = {
            'newsbot_url': newsbot_data.get('url', ''),
            'skip_hot': skip_hot
        }
        
        paths = self.site_gen.generate(
            date=report_date,
            events=events,
            posts=all_posts,
            metadata=metadata
        )
        
        # 完成
        logger.info("=" * 60)
        logger.info("✅ 大厂日报 v4 生成完成!")
        logger.info(f"   📅 日期: {report_date}")
        logger.info(f"   📰 事件: {len(events)} 个")
        logger.info(f"   ✍️ 文案: {len(all_posts)} 篇")
        logger.info(f"   📁 输出: {paths.get('html', '')}")
        logger.info("=" * 60)
        
        return {
            'success': True,
            'date': report_date,
            'events_count': len(events),
            'posts_count': len(all_posts),
            'output_paths': {k: str(v) for k, v in paths.items()}
        }


async def main():
    """入口函数"""
    parser = argparse.ArgumentParser(description='大厂日报 v4 - 完整版')
    parser.add_argument('--date', type=str, default=None, 
                        help='指定日期 YYYY-MM-DD，默认最新')
    parser.add_argument('--max-events', type=int, default=10, 
                        help='最大事件数量')
    parser.add_argument('--posts-per-event', type=int, default=2, 
                        help='每个事件生成几种风格')
    parser.add_argument('--skip-hot', action='store_true', 
                        help='跳过热搜采集')
    parser.add_argument('--skip-images', action='store_true', 
                        help='跳过封面图生成')
    parser.add_argument('--output-dir', type=str, default='public', 
                        help='输出目录')
    
    args = parser.parse_args()
    
    # 创建必要目录
    Path("logs").mkdir(exist_ok=True)
    Path(args.output_dir).mkdir(exist_ok=True)
    
    # 运行
    app = DachangDailyV4(output_dir=args.output_dir)
    result = await app.run(
        date=args.date,
        max_events=args.max_events,
        posts_per_event=args.posts_per_event,
        skip_hot=args.skip_hot,
        skip_images=args.skip_images
    )
    
    if not result.get('success'):
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
