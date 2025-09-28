"""
AI Trend Scraper Module

This module handles scraping AI news and trends from various sources
configured in the sources.yaml file.
"""

import asyncio
import aiohttp
import logging
from typing import List, Dict, Optional, Set
from datetime import datetime, timedelta
import json
import os
from dataclasses import dataclass
from bs4 import BeautifulSoup
import yaml
from urllib.parse import urljoin, urlparse
import hashlib

from config.settings import settings

# Configure logging
logging.basicConfig(level=getattr(logging, settings.LOG_LEVEL))
logger = logging.getLogger(__name__)

@dataclass
class TrendArticle:
    """Data class for trend articles"""
    title: str
    url: str
    source: str
    content: str
    published_date: Optional[datetime]
    keywords: List[str]
    category: str
    priority: int
    hash_id: str

class TrendScraper:
    """Main class for scraping AI trends and news"""
    
    def __init__(self):
        self.sources_config = self._load_sources_config()
        self.session: Optional[aiohttp.ClientSession] = None
        self.scraped_articles: List[TrendArticle] = []
        self.seen_urls: Set[str] = set()
        
    def _load_sources_config(self) -> Dict:
        """Load sources configuration from YAML file"""
        config_path = os.path.join("config", "sources.yaml")
        try:
            with open(config_path, 'r', encoding='utf-8') as file:
                return yaml.safe_load(file)
        except FileNotFoundError:
            logger.error(f"Sources config file not found: {config_path}")
            return {"ai_news_sources": [], "trend_keywords": {"hot_topics": []}}
    
    async def __aenter__(self):
        """Async context manager entry"""
        connector = aiohttp.TCPConnector(limit=10, limit_per_host=5)
        timeout = aiohttp.ClientTimeout(total=settings.REQUEST_TIMEOUT)
        self.session = aiohttp.ClientSession(
            connector=connector,
            timeout=timeout,
            headers={
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
            }
        )
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit"""
        if self.session:
            await self.session.close()
    
    def _generate_hash_id(self, title: str, url: str) -> str:
        """Generate unique hash ID for article"""
        content = f"{title}_{url}"
        return hashlib.md5(content.encode()).hexdigest()[:12]
    
    async def _fetch_page(self, url: str) -> Optional[str]:
        """Fetch a single web page"""
        try:
            await asyncio.sleep(settings.SCRAPING_DELAY)  # Rate limiting
            
            async with self.session.get(url) as response:
                if response.status == 200:
                    return await response.text()
                else:
                    logger.warning(f"Failed to fetch {url}: Status {response.status}")
                    return None
        except Exception as e:
            logger.error(f"Error fetching {url}: {str(e)}")
            return None
    
    def _extract_articles_from_page(self, html: str, source_config: Dict) -> List[Dict]:
        """Extract article links and titles from HTML"""
        soup = BeautifulSoup(html, 'html.parser')
        articles = []
        
        try:
            selector = source_config.get('selector', 'a')
            elements = soup.select(selector)
            
            for element in elements[:20]:  # Limit to 20 articles per source
                title = element.get_text(strip=True)
                href = element.get('href', '')
                
                if not title or not href:
                    continue
                
                # Convert relative URLs to absolute
                if href.startswith('/'):
                    base_url = f"{urlparse(source_config['url']).scheme}://{urlparse(source_config['url']).netloc}"
                    href = urljoin(base_url, href)
                elif not href.startswith('http'):
                    href = urljoin(source_config['url'], href)
                
                if href not in self.seen_urls:
                    articles.append({
                        'title': title,
                        'url': href,
                        'source': source_config['name'],
                        'priority': source_config.get('priority', 3)
                    })
                    self.seen_urls.add(href)
        
        except Exception as e:
            logger.error(f"Error extracting articles from {source_config['name']}: {str(e)}")
        
        return articles
    
    def _categorize_article(self, title: str, content: str) -> str:
        """Categorize article based on content"""
        title_lower = title.lower()
        content_lower = content.lower()
        text = f"{title_lower} {content_lower}"
        
        # Define category keywords
        categories = {
            "breakthrough": ["breakthrough", "advance", "milestone", "achievement", "discovery"],
            "product_launch": ["launch", "release", "announce", "unveil", "introduce"],
            "research_paper": ["paper", "study", "research", "arxiv", "published"],
            "funding_news": ["funding", "investment", "raise", "million", "billion", "series"],
            "acquisition": ["acquire", "acquisition", "merger", "buy", "purchase"],
            "conference": ["conference", "summit", "event", "keynote", "presentation"],
            "opinion": ["opinion", "analysis", "perspective", "view", "think"],
            "tutorial": ["tutorial", "guide", "how-to", "learn", "course"]
        }
        
        for category, keywords in categories.items():
            if any(keyword in text for keyword in keywords):
                return category
        
        return "industry_trend"
    
    def _extract_keywords(self, title: str, content: str) -> List[str]:
        """Extract relevant AI keywords from article"""
        text = f"{title} {content}".lower()
        keywords = []
        
        hot_topics = self.sources_config.get('trend_keywords', {}).get('hot_topics', [])
        emerging_topics = self.sources_config.get('trend_keywords', {}).get('emerging_topics', [])
        
        all_keywords = hot_topics + emerging_topics
        
        for keyword in all_keywords:
            if keyword.lower() in text:
                keywords.append(keyword)
        
        return list(set(keywords))[:10]  # Limit to 10 keywords
    
    async def _fetch_article_content(self, article_url: str) -> str:
        """Fetch and extract main content from article"""
        html = await self._fetch_page(article_url)
        if not html:
            return ""
        
        soup = BeautifulSoup(html, 'html.parser')
        
        # Try common content selectors
        content_selectors = [
            'article',
            '.post-content',
            '.article-content',
            '.entry-content',
            '.content',
            'main p',
            '.story-body'
        ]
        
        content = ""
        for selector in content_selectors:
            elements = soup.select(selector)
            if elements:
                content = ' '.join([elem.get_text(strip=True) for elem in elements])
                break
        
        # Fallback to all paragraphs
        if not content:
            paragraphs = soup.find_all('p')
            content = ' '.join([p.get_text(strip=True) for p in paragraphs])
        
        return content[:2000]  # Limit content length
    
    async def scrape_trends(self, max_articles: int = 50) -> List[TrendArticle]:
        """Main method to scrape AI trends from all configured sources"""
        if not self.session:
            raise RuntimeError("TrendScraper must be used as async context manager")
        
        logger.info("Starting AI trend scraping...")
        
        # Load existing cache
        self._load_cached_articles()
        
        all_raw_articles = []
        
        # Scrape from all configured sources
        sources = self.sources_config.get('ai_news_sources', [])
        for source in sources:
            logger.info(f"Scraping {source['name']}...")
            
            html = await self._fetch_page(source['url'])
            if html:
                articles = self._extract_articles_from_page(html, source)
                all_raw_articles.extend(articles)
        
        logger.info(f"Found {len(all_raw_articles)} articles across all sources")
        
        # Process articles and fetch content
        processed_articles = []
        for raw_article in all_raw_articles[:max_articles]:
            try:
                content = await self._fetch_article_content(raw_article['url'])
                keywords = self._extract_keywords(raw_article['title'], content)
                
                # Skip articles without relevant AI keywords
                if not keywords:
                    continue
                
                article = TrendArticle(
                    title=raw_article['title'],
                    url=raw_article['url'],
                    source=raw_article['source'],
                    content=content,
                    published_date=datetime.now(),
                    keywords=keywords,
                    category=self._categorize_article(raw_article['title'], content),
                    priority=raw_article['priority'],
                    hash_id=self._generate_hash_id(raw_article['title'], raw_article['url'])
                )
                
                processed_articles.append(article)
                logger.info(f"Processed: {article.title[:50]}...")
                
            except Exception as e:
                logger.error(f"Error processing article {raw_article['url']}: {str(e)}")
                continue
        
        # Sort by priority and recency
        processed_articles.sort(key=lambda x: (x.priority, x.published_date), reverse=True)
        
        # Cache results
        self._cache_articles(processed_articles)
        
        logger.info(f"Successfully scraped {len(processed_articles)} AI trend articles")
        return processed_articles
    
    def _load_cached_articles(self) -> None:
        """Load previously cached articles"""
        cache_file = os.path.join(settings.TRENDS_DATA_DIR, "cached_trends.json")
        if os.path.exists(cache_file):
            try:
                with open(cache_file, 'r', encoding='utf-8') as f:
                    cached_data = json.load(f)
                    
                cutoff_time = datetime.now() - timedelta(hours=settings.CACHE_DURATION_HOURS)
                
                for item in cached_data:
                    cached_time = datetime.fromisoformat(item['published_date'])
                    if cached_time > cutoff_time:
                        self.seen_urls.add(item['url'])
                        
            except Exception as e:
                logger.error(f"Error loading cached articles: {str(e)}")
    
    def _cache_articles(self, articles: List[TrendArticle]) -> None:
        """Cache articles to avoid re-scraping"""
        cache_file = os.path.join(settings.TRENDS_DATA_DIR, "cached_trends.json")
        
        # Ensure directory exists
        os.makedirs(settings.TRENDS_DATA_DIR, exist_ok=True)
        
        try:
            cache_data = []
            for article in articles:
                cache_data.append({
                    'title': article.title,
                    'url': article.url,
                    'source': article.source,
                    'content': article.content,
                    'published_date': article.published_date.isoformat(),
                    'keywords': article.keywords,
                    'category': article.category,
                    'priority': article.priority,
                    'hash_id': article.hash_id
                })
            
            with open(cache_file, 'w', encoding='utf-8') as f:
                json.dump(cache_data[-settings.MAX_CACHED_ARTICLES:], f, indent=2, ensure_ascii=False)
                
        except Exception as e:
            logger.error(f"Error caching articles: {str(e)}")
    
    def get_trending_keywords(self, articles: List[TrendArticle], top_n: int = 10) -> List[str]:
        """Get most trending keywords from scraped articles"""
        keyword_counts = {}
        
        for article in articles:
            for keyword in article.keywords:
                keyword_counts[keyword] = keyword_counts.get(keyword, 0) + article.priority
        
        # Sort by count (weighted by priority)
        sorted_keywords = sorted(keyword_counts.items(), key=lambda x: x[1], reverse=True)
        return [keyword for keyword, count in sorted_keywords[:top_n]]

# Usage example
async def main():
    """Example usage of TrendScraper"""
    async with TrendScraper() as scraper:
        articles = await scraper.scrape_trends(max_articles=30)
        
        print(f"Scraped {len(articles)} articles")
        for article in articles[:5]:
            print(f"- {article.title}")
            print(f"  Keywords: {', '.join(article.keywords)}")
            print(f"  Category: {article.category}")
            print()

if __name__ == "__main__":
    asyncio.run(main())
