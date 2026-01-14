"""
封面图生成器
使用 Gemini 3 Pro Image Preview (Nano Banana Pro) 生成统一风格的小红书封面图
"""

import os
import base64
import hashlib
from pathlib import Path
from typing import Optional, Dict, Any

from loguru import logger

try:
    from google import genai
    from google.genai import types
    USE_NEW_SDK = True
except ImportError:
    USE_NEW_SDK = False


class ImageGenerator:
    """封面图生成器"""
    
    # Gemini 3 Pro Image (Nano Banana Pro)
    IMAGE_MODEL = "gemini-3-pro-image-preview"
    
    # 统一风格配置 - 新闻主题
    STYLE_CONFIG = {
        # 基础风格
        "base_style": "modern minimalist tech news cover, clean design, professional",
        
        # 配色方案（深色科技风）
        "color_scheme": "dark background with gradient purple and blue (#667eea to #764ba2), white and light gray text areas",
        
        # 排版风格
        "layout": "asymmetric layout, large bold headline area, subtle tech patterns",
        
        # 质量要求
        "quality": "high quality, 4K resolution, sharp details, modern typography",
        
        # 避免的元素
        "negative": "cluttered, cheap looking, stock photo style, watermarks, text, words, letters",
    }
    
    # 公司特定视觉元素
    COMPANY_VISUALS = {
        "字节跳动": "abstract flowing data streams, dynamic motion blur, energetic",
        "腾讯": "connected network nodes, social media icons silhouette, green accents",
        "阿里巴巴": "e-commerce elements, orange accents, cloud computing imagery",
        "美团": "food delivery motifs, yellow accents, urban lifestyle",
        "拼多多": "agricultural and retail mix, red accents, community feel",
        "京东": "logistics and delivery, red accents, robotic elements",
        "百度": "AI and search visualization, blue accents, neural network patterns",
        "小米": "smart devices silhouette, orange accents, minimalist tech",
        "华为": "5G waves, red accents, telecommunications imagery",
        "快手": "video play buttons, orange accents, creator economy",
        "哔哩哔哩": "anime-inspired, pink and blue accents, youth culture",
        "小红书": "lifestyle aesthetic, red accents, social commerce",
        "滴滴": "urban mobility, orange accents, city map patterns",
        "网易": "gaming and music, red accents, creative media",
    }
    
    # 话题特定视觉元素
    TOPIC_VISUALS = {
        "裁员": "abstract falling figures, muted colors, corporate building silhouette",
        "融资": "upward arrows, golden accents, growth charts",
        "IPO": "stock market visualization, celebration confetti, milestone marker",
        "AI": "neural network, glowing nodes, futuristic hologram effect",
        "大模型": "large language model visualization, data flow, brain-computer interface",
        "招聘": "handshake silhouette, opportunity doors, bright hopeful tones",
        "财报": "financial charts, growth indicators, quarterly report aesthetic",
        "收购": "merger visualization, two entities becoming one, deal handshake",
        "产品": "product launch stage, spotlight effect, unveiling moment",
    }
    
    def __init__(self, output_dir: str = "public/images"):
        """
        Args:
            output_dir: 图片输出目录
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        self.client = self._init_client()
        
        if self.client:
            logger.info("✅ 图片生成器初始化成功 (Gemini 3 Pro Image)")
        else:
            logger.warning("⚠️ 图片生成器初始化失败，将跳过图片生成")
    
    def _init_client(self):
        """初始化客户端"""
        api_key = os.getenv('GOOGLE_API_KEY')
        if not api_key:
            return None
        
        if USE_NEW_SDK:
            try:
                return genai.Client(api_key=api_key)
            except Exception as e:
                logger.error(f"初始化失败: {e}")
                return None
        return None
    
    def generate(self, 
                 event: Dict[str, Any],
                 post: Dict[str, Any] = None) -> Optional[str]:
        """
        为事件/帖子生成封面图
        
        Args:
            event: 事件数据
            post: 帖子数据（可选）
            
        Returns:
            生成的图片路径，失败返回None
        """
        if not self.client:
            return None
        
        try:
            # 构建prompt
            prompt = self._build_prompt(event, post)
            
            # 生成图片ID（用于缓存）
            image_id = self._generate_id(event, post)
            image_path = self.output_dir / f"{image_id}.png"
            
            # 检查缓存
            if image_path.exists():
                logger.debug(f"使用缓存图片: {image_path}")
                return str(image_path)
            
            logger.info(f"🎨 生成封面图: {event.get('title', '')[:30]}...")
            
            # 调用 Gemini 3 Pro Image (Nano Banana Pro)
            response = self.client.models.generate_content(
                model=self.IMAGE_MODEL,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_modalities=["image", "text"],
                )
            )
            
            # 提取图片
            if response.candidates and response.candidates[0].content.parts:
                for part in response.candidates[0].content.parts:
                    if hasattr(part, 'inline_data') and part.inline_data:
                        image_data = part.inline_data.data
                        # 如果是 base64 字符串需要解码
                        if isinstance(image_data, str):
                            import base64
                            image_data = base64.b64decode(image_data)
                        
                        with open(image_path, 'wb') as f:
                            f.write(image_data)
                        
                        logger.info(f"✅ 图片已保存: {image_path}")
                        return str(image_path)
            
            logger.warning("图片生成返回空结果")
            return None
                
        except Exception as e:
            logger.error(f"图片生成失败: {e}")
            return None
    
    def _build_prompt(self, event: Dict, post: Dict = None) -> str:
        """构建图片生成prompt"""
        
        # 基础风格
        style = self.STYLE_CONFIG
        prompt_parts = [
            style["base_style"],
            style["color_scheme"],
            style["layout"],
            style["quality"],
        ]
        
        # 公司特定视觉
        company = event.get('primary_company', '')
        if company and company in self.COMPANY_VISUALS:
            prompt_parts.append(self.COMPANY_VISUALS[company])
        
        # 话题特定视觉
        topics = event.get('topics', [])
        for topic in topics[:2]:  # 最多2个话题
            if topic in self.TOPIC_VISUALS:
                prompt_parts.append(self.TOPIC_VISUALS[topic])
                break
        
        # 如果有封面描述提示
        if post and post.get('cover_prompt'):
            prompt_parts.append(f"theme: {post['cover_prompt']}")
        
        # 组合prompt
        prompt = ", ".join(prompt_parts)
        
        # 添加负面提示（Imagen 3 支持）
        prompt += f". Avoid: {style['negative']}"
        
        return prompt
    
    def _generate_id(self, event: Dict, post: Dict = None) -> str:
        """生成图片唯一ID"""
        key = event.get('id', '') + (post.get('persona_id', '') if post else '')
        return hashlib.md5(key.encode()).hexdigest()[:16]
    
    async def generate_batch(self, 
                             events: list,
                             posts_by_event: Dict[str, list]) -> Dict[str, str]:
        """
        批量生成封面图
        
        Args:
            events: 事件列表
            posts_by_event: 按事件ID分组的帖子
            
        Returns:
            {event_id: image_path, ...}
        """
        results = {}
        
        for event in events:
            event_id = event.get('id', '')
            
            # 为事件生成一张封面图（所有帖子共用）
            posts = posts_by_event.get(event_id, [])
            post = posts[0] if posts else None
            
            image_path = self.generate(event, post)
            if image_path:
                results[event_id] = image_path
        
        return results


# 备用方案：使用 Gemini 2.0 Flash 的图像生成能力
class GeminiImageGenerator:
    """
    备用图片生成器 - 使用 Gemini 2.0 Flash 实验版
    注意：这是实验性功能，可能不稳定
    """
    
    MODEL = "gemini-2.0-flash-exp"
    
    def __init__(self, output_dir: str = "public/images"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        api_key = os.getenv('GOOGLE_API_KEY')
        if api_key and USE_NEW_SDK:
            self.client = genai.Client(api_key=api_key)
        else:
            self.client = None
    
    def generate(self, prompt: str, filename: str) -> Optional[str]:
        """生成图片（实验性）"""
        if not self.client:
            return None
        
        try:
            response = self.client.models.generate_content(
                model=self.MODEL,
                contents=f"Generate an image: {prompt}",
                config=types.GenerateContentConfig(
                    response_modalities=["image", "text"],
                )
            )
            
            # 提取图片
            for part in response.candidates[0].content.parts:
                if hasattr(part, 'inline_data') and part.inline_data:
                    image_data = base64.b64decode(part.inline_data.data)
                    image_path = self.output_dir / filename
                    with open(image_path, 'wb') as f:
                        f.write(image_data)
                    return str(image_path)
            
            return None
            
        except Exception as e:
            logger.error(f"Gemini图片生成失败: {e}")
            return None
