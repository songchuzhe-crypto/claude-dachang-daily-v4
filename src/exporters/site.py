"""
静态站点生成器
生成类似 newsbot 的可部署静态站点
"""

import json
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Any

from loguru import logger


class SiteGenerator:
    """静态站点生成器"""
    
    def __init__(self, output_dir: str = "public"):
        self.output_dir = Path(output_dir)
        self.reports_dir = self.output_dir / "reports"
        
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.reports_dir.mkdir(parents=True, exist_ok=True)
        (self.output_dir / "images").mkdir(exist_ok=True)
    
    def generate(self, 
                 date: str,
                 events: List[Dict],
                 posts: List[Dict],
                 metadata: Dict = None) -> Dict[str, Path]:
        paths = {}
        
        # 1. JSON数据
        report_data = self._build_report_data(date, events, posts, metadata)
        json_path = self.reports_dir / f"{date}.json"
        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(report_data, f, ensure_ascii=False, indent=2)
        paths['json'] = json_path
        
        # 2. HTML页面
        html_path = self.reports_dir / f"{date}.html"
        html_content = self._render_report_html(report_data)
        with open(html_path, 'w', encoding='utf-8') as f:
            f.write(html_content)
        paths['html'] = html_path
        
        # 3. 更新manifest
        manifest_path = self._update_manifest(date, report_data)
        paths['manifest'] = manifest_path
        
        logger.info(f"📄 站点生成完成: {html_path}")
        
        return paths
    
    def _build_report_data(self, date: str, events: List[Dict], posts: List[Dict], metadata: Dict = None) -> Dict:
        posts_by_event = {}
        for post in posts:
            event_id = post.get('event_id', '')
            if event_id not in posts_by_event:
                posts_by_event[event_id] = []
            posts_by_event[event_id].append(post)
        
        events_data = []
        for event in events:
            event_id = event.get('id', '')
            event_posts = posts_by_event.get(event_id, [])
            
            events_data.append({
                'id': event_id,
                'title': event.get('title', ''),
                'summary': event.get('summary', ''),
                'companies': event.get('companies', []),
                'people': event.get('people', []),
                'topics': event.get('topics', []),
                'primary_company': event.get('primary_company', ''),
                'heat_score': event.get('heat_score', 0),
                'source_count': event.get('source_count', 1),
                'sources': event.get('sources', []),
                'cover_image': event.get('cover_image', ''),
                'posts': [
                    {
                        'persona_id': p.get('persona_id', ''),
                        'persona_name': p.get('persona_name', ''),
                        'account_name': p.get('account_name', ''),
                        'title': p.get('title', ''),
                        'titles_alt': p.get('titles_alt', []),
                        'content': p.get('content', ''),
                        'tags': p.get('tags', []),
                        'cover_prompt': p.get('cover_prompt', '')
                    }
                    for p in event_posts
                ]
            })
        
        return {
            'date': date,
            'generated_at': datetime.now().isoformat(),
            'metadata': metadata or {},
            'stats': {
                'total_events': len(events),
                'total_posts': len(posts),
                'companies': list(set(e.get('primary_company', '') for e in events if e.get('primary_company')))
            },
            'events': events_data
        }
    
    def _render_report_html(self, data: Dict) -> str:
        date = data.get('date', '')
        events = data.get('events', [])
        stats = data.get('stats', {})
        
        events_html = ""
        for i, event in enumerate(events, 1):
            sources_html = ""
            for src in event.get('sources', [])[:5]:
                src_title = src.get('title', '')[:60]
                sources_html += f'''<div class="source-item"><span class="source-badge">{src.get('source', 'NewsBot')}</span><span class="source-title">{src_title}</span></div>'''
            
            # 封面图
            cover_image = event.get('cover_image', '')
            cover_html = ""
            if cover_image:
                # 相对路径
                img_name = Path(cover_image).name
                cover_html = f'<div class="event-cover"><img src="../images/{img_name}" alt="封面图" loading="lazy"></div>'
            
            posts_html = ""
            for post in event.get('posts', []):
                tags_html = ' '.join(post.get('tags', []))
                content_escaped = post.get('content', '').replace('\n', '<br>').replace("'", "\\'").replace('"', '&quot;')
                title_escaped = post.get('title', '').replace("'", "\\'").replace('"', '&quot;')
                
                posts_html += f'''
                <div class="post-card" data-persona="{post.get('persona_id', '')}">
                    <div class="post-header">
                        <span class="persona-badge persona-{post.get('persona_id', 'default')}">{post.get('persona_name', '')}</span>
                        <span class="account-name">@{post.get('account_name', '')}</span>
                    </div>
                    <h4 class="post-title">{post.get('title', '')}</h4>
                    <div class="post-content">{content_escaped}</div>
                    <div class="post-tags">{tags_html}</div>
                    <button class="copy-btn" onclick="copyPost(this, '{title_escaped}', '{content_escaped.replace('<br>', chr(10))}', '{tags_html}')">📋 复制文案</button>
                </div>'''
            
            company_tags = ''.join([f'<span class="company-tag">{c}</span>' for c in event.get('companies', [])[:3]])
            
            events_html += f'''
            <article class="event-card">
                <div class="event-header">
                    <div class="event-rank">#{i}</div>
                    <div class="company-tags">{company_tags}</div>
                    <span class="heat">🔥 {event.get('source_count', 1)} 源</span>
                </div>
                {cover_html}
                <h2 class="event-title">{event.get('title', '')}</h2>
                <p class="event-summary">{event.get('summary', '')[:300]}</p>
                <details class="sources-section">
                    <summary>📚 来源引用 ({len(event.get('sources', []))})</summary>
                    <div class="sources-list">{sources_html}</div>
                </details>
                <div class="posts-section">
                    <h3>✍️ 小红书文案</h3>
                    <div class="posts-grid">{posts_html}</div>
                </div>
            </article>'''
        
        return f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>大厂日报 - {date}</title>
    <link rel="icon" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'><text y='.9em' font-size='90'>🏢</text></svg>">
    <style>
        :root {{
            --primary: #667eea;
            --secondary: #764ba2;
            --bg-dark: #0a0a0f;
            --bg-card: #12121a;
            --bg-inner: #0d0d14;
            --text: #e8e8e8;
            --text-muted: #8888a0;
            --border: rgba(102, 126, 234, 0.15);
            --success: #10b981;
        }}
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', 'PingFang SC', sans-serif;
            background: var(--bg-dark);
            color: var(--text);
            line-height: 1.7;
        }}
        .header {{
            background: rgba(10, 10, 15, 0.95);
            border-bottom: 1px solid var(--border);
            padding: 16px 20px;
            position: sticky;
            top: 0;
            z-index: 100;
            backdrop-filter: blur(20px);
            display: flex;
            justify-content: space-between;
            align-items: center;
            max-width: 900px;
            margin: 0 auto;
        }}
        .back-link {{ color: var(--primary); text-decoration: none; }}
        .header-title {{
            font-weight: 600;
            background: linear-gradient(135deg, var(--primary), var(--secondary));
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }}
        .hero {{
            max-width: 900px;
            margin: 0 auto;
            padding: 50px 20px 40px;
            text-align: center;
        }}
        .hero-date {{
            font-size: 3rem;
            font-weight: 800;
            background: linear-gradient(135deg, var(--primary), var(--secondary));
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            margin-bottom: 12px;
        }}
        .hero-subtitle {{ color: var(--text-muted); margin-bottom: 30px; }}
        .stats {{ display: flex; justify-content: center; gap: 40px; }}
        .stat-value {{ font-size: 2rem; font-weight: 700; color: var(--primary); }}
        .stat-label {{ font-size: 0.9rem; color: var(--text-muted); }}
        .main {{ max-width: 900px; margin: 0 auto; padding: 0 20px 60px; }}
        .event-card {{
            background: var(--bg-card);
            border: 1px solid var(--border);
            border-radius: 16px;
            padding: 24px;
            margin-bottom: 24px;
        }}
        .event-header {{
            display: flex;
            align-items: center;
            gap: 12px;
            margin-bottom: 14px;
            flex-wrap: wrap;
        }}
        .event-rank {{
            background: linear-gradient(135deg, var(--primary), var(--secondary));
            color: white;
            padding: 4px 12px;
            border-radius: 8px;
            font-weight: 700;
        }}
        .event-cover {{
            margin: 16px 0;
            border-radius: 12px;
            overflow: hidden;
        }}
        .event-cover img {{
            width: 100%;
            max-height: 300px;
            object-fit: cover;
            display: block;
        }}
        .company-tags {{ display: flex; gap: 8px; }}
        .company-tag {{
            background: rgba(102, 126, 234, 0.15);
            color: var(--primary);
            padding: 4px 10px;
            border-radius: 6px;
            font-size: 0.85rem;
        }}
        .heat {{ color: var(--text-muted); font-size: 0.9rem; margin-left: auto; }}
        .event-title {{ font-size: 1.3rem; margin-bottom: 10px; }}
        .event-summary {{ color: var(--text-muted); margin-bottom: 20px; }}
        .sources-section {{
            background: var(--bg-inner);
            border-radius: 10px;
            margin-bottom: 20px;
        }}
        .sources-section summary {{
            padding: 12px 16px;
            cursor: pointer;
            color: var(--text-muted);
        }}
        .sources-list {{ padding: 0 16px 16px; }}
        .source-item {{
            display: flex;
            align-items: center;
            gap: 10px;
            padding: 8px 0;
            border-bottom: 1px solid var(--border);
        }}
        .source-item:last-child {{ border-bottom: none; }}
        .source-badge {{
            background: var(--secondary);
            color: white;
            padding: 2px 8px;
            border-radius: 4px;
            font-size: 0.8rem;
        }}
        .source-title {{ color: var(--text-muted); font-size: 0.9rem; }}
        .posts-section h3 {{ margin-bottom: 16px; font-size: 1rem; }}
        .posts-grid {{ display: flex; flex-direction: column; gap: 14px; }}
        .post-card {{
            background: var(--bg-inner);
            border: 1px solid var(--border);
            border-radius: 12px;
            padding: 18px;
        }}
        .post-header {{
            display: flex;
            align-items: center;
            gap: 10px;
            margin-bottom: 12px;
        }}
        .persona-badge {{
            padding: 3px 10px;
            border-radius: 5px;
            font-size: 0.85rem;
        }}
        .persona-gossip {{ background: #ff6b6b22; color: #ff6b6b; }}
        .persona-job {{ background: #4ecdc422; color: #4ecdc4; }}
        .persona-biz {{ background: #45b7d122; color: #45b7d1; }}
        .persona-pm {{ background: #96f2d722; color: #96f2d7; }}
        .persona-toolkit {{ background: #f9ca2422; color: #f9ca24; }}
        .persona-default {{ background: rgba(102,126,234,0.2); color: var(--primary); }}
        .account-name {{ color: var(--text-muted); font-size: 0.85rem; }}
        .post-title {{ font-size: 1.05rem; margin-bottom: 10px; }}
        .post-content {{
            color: var(--text-muted);
            font-size: 0.95rem;
            margin-bottom: 12px;
            max-height: 180px;
            overflow-y: auto;
        }}
        .post-tags {{ color: var(--primary); font-size: 0.9rem; margin-bottom: 14px; }}
        .copy-btn {{
            background: linear-gradient(135deg, var(--primary), var(--secondary));
            color: white;
            border: none;
            padding: 8px 16px;
            border-radius: 6px;
            cursor: pointer;
            font-size: 0.9rem;
        }}
        .copy-btn:hover {{ opacity: 0.9; }}
        .copy-btn.copied {{ background: var(--success); }}
        .footer {{
            border-top: 1px solid var(--border);
            padding: 30px 20px;
            text-align: center;
            color: var(--text-muted);
            font-size: 0.9rem;
        }}
        .footer a {{ color: var(--primary); text-decoration: none; }}
        .toast {{
            position: fixed;
            bottom: 30px;
            left: 50%;
            transform: translateX(-50%) translateY(100px);
            background: var(--success);
            color: white;
            padding: 12px 24px;
            border-radius: 8px;
            opacity: 0;
            transition: all 0.3s;
            z-index: 1000;
        }}
        .toast.show {{ transform: translateX(-50%) translateY(0); opacity: 1; }}
        @media (max-width: 640px) {{
            .hero-date {{ font-size: 2.2rem; }}
            .event-header {{ flex-direction: column; align-items: flex-start; }}
            .heat {{ margin-left: 0; }}
        }}
    </style>
</head>
<body>
    <header class="header">
        <a href="../index.html" class="back-link">← 返回首页</a>
        <span class="header-title">🏢 大厂日报</span>
    </header>
    <section class="hero">
        <h1 class="hero-date">{date}</h1>
        <p class="hero-subtitle">中国互联网大厂资讯 · 小红书风格内容</p>
        <div class="stats">
            <div><div class="stat-value">{stats.get('total_events', 0)}</div><div class="stat-label">事件</div></div>
            <div><div class="stat-value">{stats.get('total_posts', 0)}</div><div class="stat-label">文案</div></div>
            <div><div class="stat-value">{len(stats.get('companies', []))}</div><div class="stat-label">公司</div></div>
        </div>
    </section>
    <main class="main">{events_html}</main>
    <footer class="footer">
        <p>主数据源: <a href="https://newsbot.justinyan.app" target="_blank">NewsBot AI科技日报</a></p>
        <p style="margin-top:8px;">热度信号: 微博热搜 · X/Twitter</p>
        <p style="margin-top:8px;">生成时间: {data.get('generated_at', '')[:19]}</p>
    </footer>
    <div class="toast" id="toast">✅ 已复制到剪贴板</div>
    <script>
        function copyPost(btn, title, content, tags) {{
            const text = title + '\\n\\n' + content.replace(/<br>/g, '\\n') + '\\n\\n' + tags;
            navigator.clipboard.writeText(text).then(() => {{
                btn.classList.add('copied');
                btn.textContent = '✅ 已复制';
                document.getElementById('toast').classList.add('show');
                setTimeout(() => {{
                    btn.classList.remove('copied');
                    btn.textContent = '📋 复制文案';
                    document.getElementById('toast').classList.remove('show');
                }}, 2000);
            }});
        }}
    </script>
</body>
</html>'''
    
    def _update_manifest(self, date: str, report_data: Dict) -> Path:
        manifest_path = self.output_dir / "manifest.json"
        
        manifest = {'reports': []}
        if manifest_path.exists():
            try:
                with open(manifest_path, 'r', encoding='utf-8') as f:
                    manifest = json.load(f)
            except:
                pass
        
        reports = manifest.get('reports', [])
        reports = [r for r in reports if r.get('date') != date]
        
        reports.append({
            'date': date,
            'title': f"大厂日报 {date}",
            'event_count': report_data.get('stats', {}).get('total_events', 0),
            'post_count': report_data.get('stats', {}).get('total_posts', 0),
            'companies': report_data.get('stats', {}).get('companies', []),
            'generated_at': report_data.get('generated_at', '')
        })
        
        reports.sort(key=lambda r: r.get('date', ''), reverse=True)
        
        manifest['reports'] = reports
        manifest['updated_at'] = datetime.now().isoformat()
        
        with open(manifest_path, 'w', encoding='utf-8') as f:
            json.dump(manifest, f, ensure_ascii=False, indent=2)
        
        return manifest_path
