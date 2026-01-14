"""
NewsBot 采集器
从 newsbot.justinyan.app 获取每日科技新闻作为事实层
"""

import re
import hashlib
from datetime import datetime
from typing import List, Dict, Any, Optional
from urllib.parse import urljoin

import aiohttp
from bs4 import BeautifulSoup
from loguru import logger


class NewsBotCollector:
    """NewsBot 数据采集器"""
    
    BASE_URL = "https://newsbot.justinyan.app"
    REPORTS_URL = "https://newsbot.justinyan.app/reports"
    
    def __init__(self):
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36'
        }
    
    async def collect(self, date: str = None) -> Dict[str, Any]:
        """
        采集NewsBot报告
        
        Args:
            date: 指定日期，格式 YYYY-MM-DD，默认最新
            
        Returns:
            {
                'date': '2026-01-13',
                'title': '报告标题',
                'url': '报告URL',
                'items': [
                    {
                        'id': 'xxx',
                        'title': '新闻标题',
                        'summary': '摘要',
                        'source': 'NewsBot',
                        'source_type': 'newsbot',
                        'published': '2026-01-13T09:00:00',
                        'url': '原文链接'
                    }
                ]
            }
        """
        try:
            # 获取报告URL
            if date:
                report_url = f"{self.BASE_URL}/reports/{date}"
            else:
                report_url = await self._get_latest_report_url()
            
            if not report_url:
                logger.warning("未找到NewsBot报告URL")
                return self._empty_result()
            
            logger.info(f"📡 采集NewsBot: {report_url}")
            
            # 获取并解析报告
            async with aiohttp.ClientSession() as session:
                async with session.get(report_url, headers=self.headers, timeout=30) as resp:
                    if resp.status != 200:
                        logger.error(f"NewsBot请求失败: {resp.status}")
                        return self._empty_result()
                    
                    html = await resp.text()
                    return self._parse_report(html, report_url)
                    
        except Exception as e:
            logger.error(f"NewsBot采集异常: {e}")
            return self._empty_result()
    
    async def _get_latest_report_url(self) -> Optional[str]:
        """获取最新报告URL"""
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(self.REPORTS_URL, headers=self.headers, timeout=30) as resp:
                    if resp.status != 200:
                        return None
                    
                    html = await resp.text()
                    soup = BeautifulSoup(html, 'html.parser')
                    
                    # 查找第一个报告链接
                    for link in soup.find_all('a', href=True):
                        href = link.get('href', '')
                        if re.match(r'/reports/\d{4}-\d{2}-\d{2}', href):
                            return urljoin(self.BASE_URL, href)
                    
                    return None
        except:
            return None
    
    def _parse_report(self, html: str, url: str) -> Dict[str, Any]:
        """解析报告内容"""
        soup = BeautifulSoup(html, 'html.parser')
        
        # 提取日期
        date_match = re.search(r'(\d{4}-\d{2}-\d{2})', url)
        date = date_match.group(1) if date_match else datetime.now().strftime('%Y-%m-%d')
        
        # 提取标题
        title_tag = soup.find('h1')
        title = title_tag.get_text(strip=True) if title_tag else f"NewsBot {date}"
        
        # 提取正文内容
        content = self._extract_content(soup)
        
        # 解析新闻条目
        items = self._extract_items(content, date)
        
        logger.info(f"✅ NewsBot解析完成: {len(items)} 条新闻")
        
        return {
            'date': date,
            'title': title,
            'url': url,
            'items': items
        }
    
    def _extract_content(self, soup: BeautifulSoup) -> str:
        """提取正文内容"""
        # 尝试多种选择器
        selectors = ['article', 'main', '.content', '.prose', '.markdown-body']
        
        for sel in selectors:
            tag = soup.select_one(sel)
            if tag:
                # 移除无用标签
                for t in tag.find_all(['script', 'style', 'nav', 'header', 'footer']):
                    t.decompose()
                return tag.get_text(separator='\n', strip=True)
        
        # 降级：获取body
        body = soup.find('body')
        if body:
            for t in body.find_all(['script', 'style', 'nav', 'header', 'footer']):
                t.decompose()
            return body.get_text(separator='\n', strip=True)
        
        return ""
    
    def _extract_items(self, content: str, date: str) -> List[Dict[str, Any]]:
        """从内容中提取新闻条目"""
        items = []
        lines = content.split('\n')
        
        current = None
        
        for line in lines:
            line = line.strip()
            if not line or len(line) < 5:
                continue
            
            # 检测标题模式
            is_title = False
            clean_line = line
            
            # 数字开头: 1. 或 1、或 1)
            if re.match(r'^\d+[\.\、\)]\s*', line):
                is_title = True
                clean_line = re.sub(r'^\d+[\.\、\)]\s*', '', line)
            # Markdown标题
            elif re.match(r'^#{1,3}\s+', line):
                is_title = True
                clean_line = re.sub(r'^#{1,3}\s+', '', line)
            # 【标题】格式
            elif line.startswith('【') and '】' in line:
                is_title = True
            # 短行+冒号（像标题）
            elif len(line) < 80 and ('：' in line or ': ' in line):
                is_title = True
            
            if is_title and len(clean_line) > 8:
                # 保存上一条
                if current and current.get('title'):
                    items.append(current)
                
                # 新条目
                current = {
                    'id': hashlib.md5(clean_line.encode()).hexdigest()[:12],
                    'title': clean_line[:120],
                    'summary': '',
                    'source': 'NewsBot',
                    'source_type': 'newsbot',
                    'published': f"{date}T09:00:00",
                    'url': ''
                }
            elif current and len(line) > 15:
                # 追加到摘要
                if len(current['summary']) < 800:
                    current['summary'] += line + ' '
        
        # 添加最后一条
        if current and current.get('title'):
            items.append(current)
        
        # 清理摘要
        for item in items:
            item['summary'] = item['summary'].strip()[:500]
        
        return items[:30]  # 最多30条
    
    def _empty_result(self) -> Dict[str, Any]:
        """返回空结果"""
        return {
            'date': datetime.now().strftime('%Y-%m-%d'),
            'title': '',
            'url': '',
            'items': []
        }
