"""
大厂过滤器
只保留与中国互联网大厂相关的新闻
"""

import re
from pathlib import Path
from typing import List, Dict, Any, Set, Tuple, Optional

import yaml
from loguru import logger


class DachangFilter:
    """大厂过滤器"""
    
    def __init__(self, whitelist_path: str = "config/whitelist.yaml"):
        """
        Args:
            whitelist_path: 白名单配置文件路径
        """
        self.whitelist = self._load_whitelist(whitelist_path)
        
        # 构建快速查找结构
        self.company_names: Set[str] = set()      # 所有公司名
        self.alias_to_company: Dict[str, str] = {}  # 别名 -> 公司名映射
        self.people_names: Set[str] = set()       # 所有人物名
        self.person_to_company: Dict[str, str] = {}  # 人物 -> 公司映射
        self.topic_keywords: Set[str] = set()     # 话题关键词
        
        self._build_index()
        
        logger.info(f"✅ 大厂过滤器初始化: {len(self.company_names)}家公司, {len(self.alias_to_company)}个别名")
    
    def _load_whitelist(self, path: str) -> dict:
        """加载白名单配置"""
        filepath = Path(path)
        if not filepath.exists():
            logger.warning(f"白名单文件不存在: {path}")
            return {}
        
        with open(filepath, 'r', encoding='utf-8') as f:
            return yaml.safe_load(f) or {}
    
    def _build_index(self):
        """构建索引"""
        # 公司及别名
        for company in self.whitelist.get('companies', []):
            name = company.get('name', '')
            if not name:
                continue
            
            self.company_names.add(name)
            self.alias_to_company[name.lower()] = name
            
            for alias in company.get('aliases', []):
                if alias:
                    self.alias_to_company[alias.lower()] = name
        
        # 人物
        for person in self.whitelist.get('people', []):
            name = person.get('name', '')
            if name:
                self.people_names.add(name)
                self.person_to_company[name] = person.get('company', '')
                
                for alias in person.get('aliases', []):
                    if alias:
                        self.people_names.add(alias)
                        self.person_to_company[alias] = person.get('company', '')
        
        # 话题关键词
        topics = self.whitelist.get('topics', {})
        for category, keywords in topics.items():
            if isinstance(keywords, list):
                self.topic_keywords.update(keywords)
    
    def get_all_keywords(self) -> Set[str]:
        """获取所有关键词（用于热搜匹配）"""
        keywords = set()
        keywords.update(self.company_names)
        keywords.update(self.alias_to_company.keys())
        keywords.update(self.people_names)
        keywords.update(self.topic_keywords)
        return keywords
    
    def filter(self, items: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        过滤新闻，只保留大厂相关
        
        Args:
            items: 新闻列表
            
        Returns:
            过滤后的新闻列表，每条新闻会添加:
            - matched_companies: 匹配到的公司列表
            - matched_people: 匹配到的人物列表
            - matched_topics: 匹配到的话题关键词
            - primary_company: 主要关联公司
        """
        filtered = []
        
        for item in items:
            title = item.get('title', '')
            summary = item.get('summary', '')
            text = f"{title} {summary}"
            
            # 匹配公司
            companies = self._match_companies(text)
            
            # 匹配人物
            people = self._match_people(text)
            
            # 匹配话题
            topics = self._match_topics(text)
            
            # 必须匹配到公司或人物才保留
            if companies or people:
                item['matched_companies'] = list(companies)
                item['matched_people'] = list(people)
                item['matched_topics'] = list(topics)
                
                # 确定主要公司
                if companies:
                    item['primary_company'] = self._get_primary_company(companies, text)
                elif people:
                    # 通过人物推断公司
                    for person in people:
                        company = self.person_to_company.get(person)
                        if company:
                            item['primary_company'] = company
                            break
                    else:
                        item['primary_company'] = ''
                else:
                    item['primary_company'] = ''
                
                filtered.append(item)
        
        logger.info(f"🎯 大厂过滤: {len(filtered)}/{len(items)} 条")
        return filtered
    
    def _match_companies(self, text: str) -> Set[str]:
        """匹配公司名"""
        matched = set()
        text_lower = text.lower()
        
        for alias, company in self.alias_to_company.items():
            if alias in text_lower:
                matched.add(company)
        
        return matched
    
    def _match_people(self, text: str) -> Set[str]:
        """匹配人物名"""
        matched = set()
        
        for name in self.people_names:
            if name in text:
                matched.add(name)
        
        return matched
    
    def _match_topics(self, text: str) -> Set[str]:
        """匹配话题关键词"""
        matched = set()
        text_lower = text.lower()
        
        for keyword in self.topic_keywords:
            if keyword.lower() in text_lower:
                matched.add(keyword)
        
        return matched
    
    def _get_primary_company(self, companies: Set[str], text: str) -> str:
        """确定主要关联公司（出现位置最靠前的）"""
        if len(companies) == 1:
            return list(companies)[0]
        
        text_lower = text.lower()
        positions = {}
        
        for company in companies:
            # 查找公司名或别名的位置
            pos = float('inf')
            
            for alias, comp in self.alias_to_company.items():
                if comp == company and alias in text_lower:
                    idx = text_lower.find(alias)
                    if idx >= 0 and idx < pos:
                        pos = idx
            
            positions[company] = pos
        
        # 返回位置最靠前的
        return min(positions, key=positions.get) if positions else list(companies)[0]
    
    def get_company_tier(self, company: str) -> str:
        """获取公司级别"""
        for comp in self.whitelist.get('companies', []):
            if comp.get('name') == company:
                return comp.get('tier', 'C')
        return 'C'
