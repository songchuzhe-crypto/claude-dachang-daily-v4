"""
内容生成器
使用 Gemini 生成小红书风格内容，支持多账号风格矩阵输出
"""

import os
import json
import asyncio
from pathlib import Path
from typing import List, Dict, Any, Optional

import yaml
from loguru import logger

# 使用稳定的 google-genai SDK
try:
    from google import genai
    from google.genai import types
    USE_NEW_SDK = True
except ImportError:
    # 降级到旧SDK
    import google.generativeai as genai
    USE_NEW_SDK = False


class ContentGenerator:
    """内容生成器"""
    
    # Gemini 3 Flash Preview (最新语言模型)
    MODEL_NAME = "gemini-3-flash-preview"
    FALLBACK_MODEL = "gemini-2.0-flash"  # 备用
    
    def __init__(self, personas_path: str = "config/personas.yaml"):
        """
        Args:
            personas_path: 账号风格配置文件路径
        """
        self.personas = self._load_personas(personas_path)
        self.client = self._init_client()
        
        logger.info(f"✅ 内容生成器初始化: {len(self.personas)} 种风格")
    
    def _load_personas(self, path: str) -> Dict:
        """加载账号风格配置"""
        filepath = Path(path)
        if filepath.exists():
            with open(filepath, 'r', encoding='utf-8') as f:
                return yaml.safe_load(f) or {}
        return {}
    
    def _init_client(self):
        """初始化Gemini客户端"""
        api_key = os.getenv('GOOGLE_API_KEY')
        if not api_key:
            raise ValueError("请设置 GOOGLE_API_KEY 环境变量")
        
        if USE_NEW_SDK:
            # 新版 google-genai SDK
            client = genai.Client(api_key=api_key)
            logger.info("使用 google-genai 新SDK")
            return client
        else:
            # 旧版 google-generativeai SDK
            genai.configure(api_key=api_key)
            logger.info("使用 google-generativeai 旧SDK")
            return genai.GenerativeModel(self.MODEL_NAME)
    
    async def generate_matrix(self, 
                              event: Dict[str, Any],
                              persona_ids: List[str] = None) -> List[Dict[str, Any]]:
        """
        为一个事件生成多种风格的内容（矩阵输出）
        
        Args:
            event: 事件数据
            persona_ids: 要使用的风格ID列表，默认使用配置中的default_personas
            
        Returns:
            生成的内容列表，每条包含:
            - persona_id: 风格ID
            - persona_name: 风格名称
            - title: 标题
            - titles_alt: 备选标题
            - content: 正文
            - tags: 话题标签
            - cover_prompt: 封面描述
        """
        if persona_ids is None:
            persona_ids = self.personas.get('default_personas', ['gossip', 'job'])
        
        posts_per_event = self.personas.get('posts_per_event', 2)
        persona_ids = persona_ids[:posts_per_event]
        
        results = []
        
        for persona_id in persona_ids:
            persona = self.personas.get('personas', {}).get(persona_id)
            if not persona:
                continue
            
            try:
                post = await self._generate_single(event, persona_id, persona)
                if post:
                    results.append(post)
            except Exception as e:
                logger.error(f"生成失败 [{persona_id}]: {e}")
        
        return results
    
    async def _generate_single(self,
                               event: Dict,
                               persona_id: str,
                               persona: Dict) -> Optional[Dict]:
        """生成单条内容"""
        
        # 构建prompt
        prompt = self._build_prompt(event, persona)
        
        try:
            if USE_NEW_SDK:
                response = self.client.models.generate_content(
                    model=self.MODEL_NAME,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        max_output_tokens=1500,
                        temperature=0.7,
                    )
                )
                text = response.text
            else:
                response = self.client.generate_content(
                    prompt,
                    generation_config={
                        'max_output_tokens': 1500,
                        'temperature': 0.7,
                    }
                )
                text = response.text
            
            # 解析JSON响应
            result = self._parse_response(text)
            
            if result:
                result['persona_id'] = persona_id
                result['persona_name'] = persona.get('name', '')
                result['account_name'] = persona.get('account_name', '')
                result['event_id'] = event.get('id', '')
                result['primary_company'] = event.get('primary_company', '')
                result['sources'] = event.get('sources', [])
            
            return result
            
        except Exception as e:
            logger.error(f"Gemini API错误: {e}")
            return self._fallback_generate(event, persona_id, persona)
    
    def _build_prompt(self, event: Dict, persona: Dict) -> str:
        """构建生成prompt"""
        
        # 事件信息
        title = event.get('title', '')
        summary = event.get('summary', '')[:500]
        company = event.get('primary_company', '')
        companies = ', '.join(event.get('companies', []))
        people = ', '.join(event.get('people', []))
        source_count = event.get('source_count', 1)
        
        # 来源引用
        sources_text = ""
        for src in event.get('sources', [])[:3]:
            sources_text += f"- {src.get('source', '')}: {src.get('title', '')}\n"
        
        # 风格要求
        persona_name = persona.get('name', '')
        tone = persona.get('tone', '')
        focus = ', '.join(persona.get('focus', []))
        emoji_style = persona.get('emoji_style', '')
        template = persona.get('template', '')
        
        prompt = f'''你是专业的小红书科技内容运营，需要用「{persona_name}」风格生成内容。

## 事件信息
标题：{title}
摘要：{summary}
主要公司：{company}
涉及公司：{companies}
涉及人物：{people}
来源数量：{source_count}

原始来源：
{sources_text}

## 风格要求
账号定位：{persona_name}
语气风格：{tone}
重点关注：{focus}
emoji风格：{emoji_style}

{template}

## 输出要求

### 1. 爆款标题（1个主标题 + 2个备选）
- 15-25字
- 符合风格定位
- 适当使用emoji

### 2. 正文（300-500字）
- 开头吸睛
- 符合风格语气
- 分段清晰
- 引导互动

### 3. 话题标签（5-8个）
必须包含：#大厂日报 #{company if company else "科技资讯"}

### 4. 封面图描述（简短）

请直接返回JSON（不要markdown代码块）：
{{
    "title": "主标题",
    "titles_alt": ["备选1", "备选2"],
    "content": "正文",
    "tags": ["#标签1", "#标签2"],
    "cover_prompt": "封面描述"
}}'''
        
        return prompt
    
    def _parse_response(self, text: str) -> Optional[Dict]:
        """解析API响应"""
        if not text:
            return None
        
        # 清理
        text = text.strip()
        
        # 移除markdown代码块
        if '```json' in text:
            text = text.split('```json')[1].split('```')[0]
        elif '```' in text:
            parts = text.split('```')
            if len(parts) >= 2:
                text = parts[1]
        
        text = text.strip()
        
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            # 尝试提取JSON部分
            import re
            match = re.search(r'\{.*\}', text, re.DOTALL)
            if match:
                try:
                    return json.loads(match.group())
                except:
                    pass
            return None
    
    def _fallback_generate(self, 
                          event: Dict, 
                          persona_id: str,
                          persona: Dict) -> Dict:
        """降级生成"""
        title = event.get('title', '')[:40]
        company = event.get('primary_company', '')
        
        emoji_map = {
            'gossip': '🍉',
            'job': '💼',
            'biz': '📊',
            'pm': '📱',
            'toolkit': '🛠️'
        }
        emoji = emoji_map.get(persona_id, '📰')
        
        return {
            'persona_id': persona_id,
            'persona_name': persona.get('name', ''),
            'account_name': persona.get('account_name', ''),
            'event_id': event.get('id', ''),
            'primary_company': company,
            'title': f"{emoji} {title}...",
            'titles_alt': [],
            'content': f"家人们！{company}又有新消息了！\n\n{event.get('summary', '')[:200]}\n\n你们怎么看？",
            'tags': ['#大厂日报', f'#{company}' if company else '#科技资讯'],
            'cover_prompt': f'{company}相关科技新闻封面',
            'sources': event.get('sources', [])
        }
