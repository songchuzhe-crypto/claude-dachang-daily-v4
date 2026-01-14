"""
事件聚类器
将相似的新闻聚类为同一事件，避免重复生成
"""

import re
import hashlib
from typing import List, Dict, Any, Set
from collections import defaultdict

from loguru import logger


class EventClusterer:
    """事件聚类器"""
    
    def __init__(self, similarity_threshold: float = 0.5):
        """
        Args:
            similarity_threshold: 标题相似度阈值（0-1）
        """
        self.threshold = similarity_threshold
    
    def cluster(self, items: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        将新闻聚类为事件
        
        Args:
            items: 新闻列表
            
        Returns:
            事件列表，每个事件包含:
            - id: 事件ID
            - title: 事件标题（选择最佳）
            - summary: 事件摘要（合并）
            - sources: 来源列表（可追溯引用）
            - companies: 关联公司列表
            - people: 关联人物列表
            - topics: 关联话题
            - primary_company: 主要公司
            - heat_score: 热度分数
            - source_count: 来源数量
        """
        if not items:
            return []
        
        # 按公司分组，加速聚类
        company_groups = defaultdict(list)
        no_company = []
        
        for item in items:
            company = item.get('primary_company', '')
            if company:
                company_groups[company].append(item)
            else:
                no_company.append(item)
        
        events = []
        
        # 对每个公司的新闻进行聚类
        for company, company_items in company_groups.items():
            company_events = self._cluster_group(company_items)
            events.extend(company_events)
        
        # 处理无公司归属的
        if no_company:
            other_events = self._cluster_group(no_company)
            events.extend(other_events)
        
        # 排序：按来源数量 + 热度
        events.sort(key=lambda e: (e['source_count'], e['heat_score']), reverse=True)
        
        logger.info(f"📦 事件聚类: {len(items)} 条新闻 → {len(events)} 个事件")
        
        return events
    
    def _cluster_group(self, items: List[Dict]) -> List[Dict]:
        """对一组新闻进行聚类"""
        if not items:
            return []
        
        clusters = []  # [[item1, item2], [item3], ...]
        used = set()
        
        for i, item in enumerate(items):
            if i in used:
                continue
            
            # 新建簇
            cluster = [item]
            used.add(i)
            
            # 找相似的
            for j, other in enumerate(items):
                if j in used or j <= i:
                    continue
                
                if self._is_similar(item, other):
                    cluster.append(other)
                    used.add(j)
            
            clusters.append(cluster)
        
        # 将簇转换为事件
        events = []
        for cluster in clusters:
            event = self._merge_cluster(cluster)
            events.append(event)
        
        return events
    
    def _is_similar(self, item1: Dict, item2: Dict) -> bool:
        """判断两条新闻是否相似"""
        title1 = item1.get('title', '')
        title2 = item2.get('title', '')
        
        if not title1 or not title2:
            return False
        
        # 方法1：关键词重叠
        keywords1 = self._extract_keywords(title1)
        keywords2 = self._extract_keywords(title2)
        
        if keywords1 and keywords2:
            overlap = len(keywords1 & keywords2)
            union = len(keywords1 | keywords2)
            jaccard = overlap / union if union > 0 else 0
            
            if jaccard >= self.threshold:
                return True
        
        # 方法2：公司+主题相同
        company1 = item1.get('primary_company', '')
        company2 = item2.get('primary_company', '')
        
        if company1 and company1 == company2:
            # 同公司，检查主题是否相似
            topics1 = set(item1.get('matched_topics', []))
            topics2 = set(item2.get('matched_topics', []))
            
            if topics1 and topics2 and topics1 & topics2:
                return True
        
        return False
    
    def _extract_keywords(self, text: str) -> Set[str]:
        """提取关键词"""
        # 简单的中文分词：提取2-4字词组
        keywords = set()
        
        # 移除标点
        text = re.sub(r'[^\w\s]', ' ', text)
        
        # 提取中文词
        chinese = re.findall(r'[\u4e00-\u9fa5]{2,6}', text)
        keywords.update(chinese)
        
        # 提取英文词
        english = re.findall(r'[a-zA-Z]{3,}', text)
        keywords.update([w.lower() for w in english])
        
        return keywords
    
    def _merge_cluster(self, cluster: List[Dict]) -> Dict:
        """将一个簇合并为一个事件"""
        if len(cluster) == 1:
            item = cluster[0]
            return {
                'id': item.get('id', hashlib.md5(item.get('title', '').encode()).hexdigest()[:12]),
                'title': item.get('title', ''),
                'summary': item.get('summary', ''),
                'sources': [
                    {
                        'title': item.get('title', ''),
                        'url': item.get('url', ''),
                        'source': item.get('source', ''),
                        'published': item.get('published', '')
                    }
                ],
                'companies': item.get('matched_companies', []),
                'people': item.get('matched_people', []),
                'topics': item.get('matched_topics', []),
                'primary_company': item.get('primary_company', ''),
                'heat_score': item.get('heat_score', 0),
                'source_count': 1
            }
        
        # 多来源合并
        # 选择最长/最好的标题
        best_title = max(cluster, key=lambda x: len(x.get('title', '')))['title']
        
        # 合并摘要
        summaries = [item.get('summary', '') for item in cluster if item.get('summary')]
        merged_summary = ' '.join(summaries)[:800] if summaries else ''
        
        # 合并来源
        sources = []
        for item in cluster:
            sources.append({
                'title': item.get('title', ''),
                'url': item.get('url', ''),
                'source': item.get('source', ''),
                'published': item.get('published', '')
            })
        
        # 合并公司、人物、话题
        all_companies = set()
        all_people = set()
        all_topics = set()
        total_heat = 0
        
        for item in cluster:
            all_companies.update(item.get('matched_companies', []))
            all_people.update(item.get('matched_people', []))
            all_topics.update(item.get('matched_topics', []))
            total_heat += item.get('heat_score', 0)
        
        # 主要公司：出现最多的
        company_count = defaultdict(int)
        for item in cluster:
            pc = item.get('primary_company', '')
            if pc:
                company_count[pc] += 1
        
        primary = max(company_count, key=company_count.get) if company_count else ''
        
        return {
            'id': hashlib.md5(best_title.encode()).hexdigest()[:12],
            'title': best_title,
            'summary': merged_summary,
            'sources': sources,
            'companies': list(all_companies),
            'people': list(all_people),
            'topics': list(all_topics),
            'primary_company': primary,
            'heat_score': total_heat,
            'source_count': len(cluster)
        }
    
    def add_heat_scores(self, 
                        items: List[Dict], 
                        hot_keywords: Dict[str, int]) -> List[Dict]:
        """
        根据热搜信号为新闻添加热度分数
        
        Args:
            items: 新闻列表
            hot_keywords: 关键词热度 {'字节': 1234567, ...}
            
        Returns:
            添加了heat_score的新闻列表
        """
        for item in items:
            heat = 0
            
            # 从匹配的公司获取热度
            for company in item.get('matched_companies', []):
                if company in hot_keywords:
                    heat = max(heat, hot_keywords[company])
            
            # 从匹配的话题获取热度
            for topic in item.get('matched_topics', []):
                if topic in hot_keywords:
                    heat = max(heat, hot_keywords[topic])
            
            item['heat_score'] = heat
        
        return items
