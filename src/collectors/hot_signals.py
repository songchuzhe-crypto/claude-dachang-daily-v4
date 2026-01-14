"""
热搜信号采集器
从微博热搜和X/Twitter获取热度信号，用于加权排序
"""

import re
import hashlib
from datetime import datetime
from typing import List, Dict, Any, Set

import aiohttp
from loguru import logger


class HotSignalCollector:
    """热搜信号采集器"""
    
    # 微博热搜API（第三方聚合）
    WEIBO_APIS = [
        "https://weibo.com/ajax/side/hotSearch",
        "https://api.vvhan.com/api/hotlist/wbHot",
        "https://api.oioweb.cn/api/common/HotList?type=weibo",
    ]
    
    # 抖音热搜API
    DOUYIN_APIS = [
        "https://api.vvhan.com/api/hotlist/douyinHot",
    ]
    
    # X/Twitter 热门（需要代理或特殊处理）
    # 这里使用第三方聚合
    TWITTER_APIS = [
        "https://api.vvhan.com/api/hotlist/twitter",
    ]
    
    def __init__(self, keywords: Set[str] = None):
        """
        Args:
            keywords: 用于匹配的关键词集合（公司名、别名等）
        """
        self.keywords = keywords or set()
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)'
        }
    
    async def collect(self) -> Dict[str, List[Dict]]:
        """
        采集所有热搜信号
        
        Returns:
            {
                'weibo': [{'title': '', 'hot': 123456, 'matched_keywords': []}],
                'douyin': [...],
                'twitter': [...]
            }
        """
        results = {
            'weibo': [],
            'douyin': [],
            'twitter': []
        }
        
        async with aiohttp.ClientSession() as session:
            # 采集微博
            weibo = await self._fetch_weibo(session)
            results['weibo'] = self._filter_by_keywords(weibo)
            
            # 采集抖音
            douyin = await self._fetch_douyin(session)
            results['douyin'] = self._filter_by_keywords(douyin)
            
            # 采集X
            twitter = await self._fetch_twitter(session)
            results['twitter'] = self._filter_by_keywords(twitter)
        
        total = sum(len(v) for v in results.values())
        logger.info(f"🔥 热搜信号: 微博{len(results['weibo'])} 抖音{len(results['douyin'])} X{len(results['twitter'])} (共{total}条匹配)")
        
        return results
    
    async def _fetch_weibo(self, session: aiohttp.ClientSession) -> List[Dict]:
        """采集微博热搜"""
        for api_url in self.WEIBO_APIS:
            try:
                async with session.get(api_url, headers=self.headers, timeout=10) as resp:
                    if resp.status != 200:
                        continue
                    
                    data = await resp.json()
                    items = self._extract_hot_items(data)
                    
                    if items:
                        return [
                            {
                                'title': item.get('word', '') or item.get('title', '') or item.get('name', ''),
                                'hot': item.get('hot', 0) or item.get('hotValue', 0) or item.get('num', 0),
                                'source': 'weibo'
                            }
                            for item in items if item
                        ]
            except Exception as e:
                logger.debug(f"微博API失败 [{api_url}]: {e}")
                continue
        
        return []
    
    async def _fetch_douyin(self, session: aiohttp.ClientSession) -> List[Dict]:
        """采集抖音热搜"""
        for api_url in self.DOUYIN_APIS:
            try:
                async with session.get(api_url, headers=self.headers, timeout=10) as resp:
                    if resp.status != 200:
                        continue
                    
                    data = await resp.json()
                    items = self._extract_hot_items(data)
                    
                    if items:
                        return [
                            {
                                'title': item.get('word', '') or item.get('title', '') or item.get('name', ''),
                                'hot': item.get('hot', 0) or item.get('hotValue', 0),
                                'source': 'douyin'
                            }
                            for item in items if item
                        ]
            except Exception as e:
                logger.debug(f"抖音API失败: {e}")
                continue
        
        return []
    
    async def _fetch_twitter(self, session: aiohttp.ClientSession) -> List[Dict]:
        """采集X/Twitter热门"""
        for api_url in self.TWITTER_APIS:
            try:
                async with session.get(api_url, headers=self.headers, timeout=10) as resp:
                    if resp.status != 200:
                        continue
                    
                    data = await resp.json()
                    items = self._extract_hot_items(data)
                    
                    if items:
                        return [
                            {
                                'title': item.get('word', '') or item.get('title', '') or item.get('name', ''),
                                'hot': item.get('hot', 0) or item.get('hotValue', 0),
                                'source': 'twitter'
                            }
                            for item in items if item
                        ]
            except Exception as e:
                logger.debug(f"X API失败: {e}")
                continue
        
        return []
    
    def _extract_hot_items(self, data: dict) -> List[dict]:
        """从API响应中提取热搜列表"""
        if not data:
            return []
        
        # 尝试各种数据格式
        if isinstance(data, list):
            return data
        
        if 'data' in data:
            d = data['data']
            if isinstance(d, list):
                return d
            if isinstance(d, dict):
                # 微博格式
                if 'realtime' in d:
                    return d['realtime']
                if 'list' in d:
                    return d['list']
        
        if 'result' in data:
            return data['result'] if isinstance(data['result'], list) else []
        
        return []
    
    def _filter_by_keywords(self, items: List[Dict]) -> List[Dict]:
        """根据关键词过滤"""
        if not self.keywords:
            return items
        
        filtered = []
        for item in items:
            title = item.get('title', '')
            if not title:
                continue
            
            # 匹配关键词
            matched = []
            title_lower = title.lower()
            for kw in self.keywords:
                if kw.lower() in title_lower:
                    matched.append(kw)
            
            if matched:
                item['matched_keywords'] = matched
                filtered.append(item)
        
        return filtered
    
    def get_hot_keywords(self, signals: Dict[str, List[Dict]]) -> Dict[str, int]:
        """
        从热搜信号中提取关键词及其热度
        
        Returns:
            {'字节': 1234567, '腾讯': 987654, ...}
        """
        keyword_heat = {}
        
        for source, items in signals.items():
            for item in items:
                for kw in item.get('matched_keywords', []):
                    hot = item.get('hot', 0)
                    if kw in keyword_heat:
                        keyword_heat[kw] = max(keyword_heat[kw], hot)
                    else:
                        keyword_heat[kw] = hot
        
        return keyword_heat
