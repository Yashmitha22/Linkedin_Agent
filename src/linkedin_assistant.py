"""
LinkedIn AI Personal Assistant

Main orchestration module that coordinates trend scraping, content generation,
and post formatting to create ready-to-publish LinkedIn posts about AI trends.
"""

import asyncio
import logging
from typing import List, Optional, Dict
from datetime import datetime, timedelta
import json
import os
from pathlib import Path

from config.settings import settings
from src.trend_scraper import TrendScraper, TrendArticle
from src.content_generator import ContentGenerator, GeneratedPost
from src.post_formatter import PostFormatter, FormattedPost

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL),
    format=settings.LOG_FORMAT,
    handlers=[
        logging.FileHandler(os.path.join(settings.LOGS_DIR, "linkedin_assistant.log")),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class LinkedInAssistant:
    """Main LinkedIn AI Personal Assistant class"""
    
    def __init__(self):
        self.scraper = None
        self.content_generator = ContentGenerator()
        self.post_formatter = PostFormatter()
        self.session_data = {}
        
        # Ensure required directories exist
        os.makedirs(settings.TRENDS_DATA_DIR, exist_ok=True)
        os.makedirs(settings.LOGS_DIR, exist_ok=True)
        os.makedirs("data/posts", exist_ok=True)
        
        logger.info("LinkedIn AI Personal Assistant initialized")
    
    async def __aenter__(self):
        """Async context manager entry"""
        self.scraper = TrendScraper()
        await self.scraper.__aenter__()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit"""
        if self.scraper:
            await self.scraper.__aexit__(exc_type, exc_val, exc_tb)
    
    async def analyze_trends(self, max_articles: int = 30, force_refresh: bool = False) -> List[TrendArticle]:
        """Analyze current AI trends by scraping news sources"""
        logger.info(f"Analyzing AI trends (max_articles: {max_articles})")
        
        try:
            # Check if we have recent cached data
            if not force_refresh:
                cached_articles = self._load_recent_articles()
                if cached_articles:
                    logger.info(f"Using {len(cached_articles)} cached articles")
                    return cached_articles
            
            # Scrape fresh articles
            articles = await self.scraper.scrape_trends(max_articles=max_articles)
            
            if not articles:
                logger.warning("No articles found during trend analysis")
                return []
            
            # Save to session data
            self.session_data['articles'] = articles
            self.session_data['analysis_time'] = datetime.now()
            
            # Get trending keywords
            trending_keywords = self.scraper.get_trending_keywords(articles)
            self.session_data['trending_keywords'] = trending_keywords
            
            logger.info(f"Analyzed {len(articles)} articles")
            logger.info(f"Top trending keywords: {', '.join(trending_keywords[:5])}")
            
            return articles
            
        except Exception as e:
            logger.error(f"Error analyzing trends: {str(e)}")
            raise
    
    def _load_recent_articles(self, max_age_hours: int = 6) -> List[TrendArticle]:
        """Load recent articles from cache"""
        cache_file = os.path.join(settings.TRENDS_DATA_DIR, "cached_trends.json")
        
        if not os.path.exists(cache_file):
            return []
        
        try:
            with open(cache_file, 'r', encoding='utf-8') as f:
                cached_data = json.load(f)
            
            cutoff_time = datetime.now() - timedelta(hours=max_age_hours)
            recent_articles = []
            
            for item in cached_data:
                published_date = datetime.fromisoformat(item['published_date'])
                if published_date > cutoff_time:
                    article = TrendArticle(**item)
                    recent_articles.append(article)
            
            return recent_articles
            
        except Exception as e:
            logger.error(f"Error loading cached articles: {str(e)}")
            return []
    
    async def generate_post(self, 
                          articles: Optional[List[TrendArticle]] = None,
                          tone: Optional[str] = None,
                          topic_focus: Optional[str] = None,
                          custom_prompt: Optional[str] = None) -> GeneratedPost:
        """Generate a LinkedIn post based on trend articles"""
        
        # Use provided articles or session articles
        if articles is None:
            articles = self.session_data.get('articles', [])
        
        if not articles:
            raise ValueError("No articles available for post generation. Run analyze_trends() first.")
        
        logger.info(f"Generating post from {len(articles)} articles")
        
        try:
            # Generate post content
            generated_post = await self.content_generator.generate_post(
                articles=articles,
                tone=tone,
                topic_focus=topic_focus,
                custom_prompt=custom_prompt
            )
            
            # Save to session
            self.session_data['generated_post'] = generated_post
            
            logger.info(f"Generated post with engagement score: {generated_post.engagement_score:.2f}")
            return generated_post
            
        except Exception as e:
            logger.error(f"Error generating post: {str(e)}")
            raise
    
    def format_post(self, 
                   generated_post: Optional[GeneratedPost] = None,
                   add_emojis: bool = False,
                   optimize_for_mobile: bool = True) -> FormattedPost:
        """Format generated post for LinkedIn"""
        
        # Use provided post or session post
        if generated_post is None:
            generated_post = self.session_data.get('generated_post')
        
        if not generated_post:
            raise ValueError("No generated post available for formatting. Run generate_post() first.")
        
        logger.info("Formatting post for LinkedIn")
        
        try:
            formatted_post = self.post_formatter.format_post(
                generated_post=generated_post,
                add_emojis=add_emojis,
                optimize_for_mobile=optimize_for_mobile
            )
            
            # Save to session
            self.session_data['formatted_post'] = formatted_post
            
            logger.info(f"Formatted post with score: {formatted_post.formatting_score:.2f}")
            return formatted_post
            
        except Exception as e:
            logger.error(f"Error formatting post: {str(e)}")
            raise
    
    async def create_complete_post(self,
                                 max_articles: int = 20,
                                 tone: Optional[str] = None,
                                 topic_focus: Optional[str] = None,
                                 add_emojis: bool = False,
                                 force_refresh: bool = False) -> FormattedPost:
        """Complete workflow: analyze trends, generate content, and format post"""
        
        logger.info("Starting complete post creation workflow")
        
        try:
            # Step 1: Analyze trends
            articles = await self.analyze_trends(max_articles=max_articles, force_refresh=force_refresh)
            
            # Step 2: Generate content
            generated_post = await self.generate_post(
                articles=articles,
                tone=tone,
                topic_focus=topic_focus
            )
            
            # Step 3: Format post
            formatted_post = self.format_post(
                generated_post=generated_post,
                add_emojis=add_emojis
            )
            
            # Step 4: Save complete post
            self._save_complete_post(formatted_post, generated_post, articles)
            
            logger.info("Complete post creation workflow finished successfully")
            return formatted_post
            
        except Exception as e:
            logger.error(f"Error in complete post creation: {str(e)}")
            raise
    
    def _save_complete_post(self, formatted_post: FormattedPost, 
                          generated_post: GeneratedPost, 
                          articles: List[TrendArticle]) -> str:
        """Save complete post data to file"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"complete_post_{timestamp}.json"
        filepath = os.path.join("data/posts", filename)
        
        # Prepare data for saving
        post_data = {
            "metadata": {
                "created_at": datetime.now().isoformat(),
                "total_articles_analyzed": len(articles),
                "source_articles": [
                    {
                        "title": article.title,
                        "source": article.source,
                        "url": article.url,
                        "keywords": article.keywords,
                        "category": article.category
                    }
                    for article in articles[:5]  # Save top 5 articles
                ],
                "trending_keywords": self.session_data.get('trending_keywords', [])
            },
            "generated_content": {
                "content": generated_post.content,
                "hashtags": generated_post.hashtags,
                "tone": generated_post.tone,
                "engagement_score": generated_post.engagement_score,
                "keywords": list(set(generated_post.keywords))
            },
            "formatted_post": {
                "content": formatted_post.content,
                "hashtags": formatted_post.hashtags,
                "total_length": formatted_post.total_length,
                "line_count": formatted_post.line_count,
                "engagement_elements": formatted_post.engagement_elements,
                "formatting_score": formatted_post.formatting_score
            },
            "ready_to_publish": {
                "full_post": f"{formatted_post.content}\n\n{formatted_post.hashtags}" if formatted_post.hashtags else formatted_post.content,
                "character_count": formatted_post.total_length
            }
        }
        
        # Save to file
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(post_data, f, indent=2, ensure_ascii=False)
        
        logger.info(f"Complete post data saved to {filepath}")
        return filepath
    
    def get_post_preview(self, formatted_post: Optional[FormattedPost] = None) -> str:
        """Get a preview of the formatted post"""
        if formatted_post is None:
            formatted_post = self.session_data.get('formatted_post')
        
        if not formatted_post:
            return "No formatted post available. Run create_complete_post() first."
        
        return self.post_formatter.get_post_preview(formatted_post)
    
    def validate_post(self, formatted_post: Optional[FormattedPost] = None) -> Dict:
        """Validate the formatted post"""
        if formatted_post is None:
            formatted_post = self.session_data.get('formatted_post')
        
        if not formatted_post:
            return {"valid": False, "error": "No formatted post available"}
        
        return self.post_formatter.validate_post(formatted_post)
    
    async def generate_multiple_options(self, 
                                      max_articles: int = 20,
                                      num_variants: int = 3) -> List[FormattedPost]:
        """Generate multiple post options for selection"""
        logger.info(f"Generating {num_variants} post variants")
        
        try:
            # Analyze trends
            articles = await self.analyze_trends(max_articles=max_articles)
            
            # Generate multiple variants
            generated_variants = await self.content_generator.generate_multiple_variants(
                articles=articles,
                num_variants=num_variants
            )
            
            # Format all variants
            formatted_variants = []
            for variant in generated_variants:
                formatted = self.format_post(variant)
                formatted_variants.append(formatted)
            
            # Sort by combined score
            formatted_variants.sort(
                key=lambda x: (x.formatting_score + 
                             self.session_data.get('generated_post', variant).engagement_score) / 2,
                reverse=True
            )
            
            logger.info(f"Generated {len(formatted_variants)} post variants")
            return formatted_variants
            
        except Exception as e:
            logger.error(f"Error generating multiple options: {str(e)}")
            raise
    
    def get_trends_summary(self) -> Dict:
        """Get summary of current trend analysis"""
        articles = self.session_data.get('articles', [])
        trending_keywords = self.session_data.get('trending_keywords', [])
        analysis_time = self.session_data.get('analysis_time')
        
        if not articles:
            return {"error": "No trend analysis available"}
        
        # Categorize articles
        categories = {}
        sources = {}
        for article in articles:
            categories[article.category] = categories.get(article.category, 0) + 1
            sources[article.source] = sources.get(article.source, 0) + 1
        
        return {
            "analysis_time": analysis_time.isoformat() if analysis_time else None,
            "total_articles": len(articles),
            "trending_keywords": trending_keywords[:10],
            "categories": dict(sorted(categories.items(), key=lambda x: x[1], reverse=True)),
            "sources": dict(sorted(sources.items(), key=lambda x: x[1], reverse=True)),
            "top_articles": [
                {
                    "title": article.title,
                    "source": article.source,
                    "keywords": article.keywords,
                    "category": article.category
                }
                for article in articles[:5]
            ]
        }

# CLI Interface Functions
async def main_interactive():
    """Interactive CLI for the LinkedIn Assistant"""
    print("🤖 LinkedIn AI Personal Assistant")
    print("=" * 50)
    
    async with LinkedInAssistant() as assistant:
        while True:
            print("\nOptions:")
            print("1. Analyze AI trends")
            print("2. Generate LinkedIn post")
            print("3. Complete workflow (analyze + generate + format)")
            print("4. Generate multiple post options")
            print("5. View trends summary")
            print("6. Preview current post")
            print("7. Validate current post")
            print("8. Exit")
            
            choice = input("\nEnter your choice (1-8): ").strip()
            
            try:
                if choice == "1":
                    max_articles = int(input("Max articles to analyze (default 20): ") or "20")
                    articles = await assistant.analyze_trends(max_articles=max_articles)
                    print(f"\n✅ Analyzed {len(articles)} articles")
                    
                elif choice == "2":
                    tone = input("Post tone (professional/casual/technical, default: professional): ").strip() or None
                    topic_focus = input("Topic focus (optional): ").strip() or None
                    
                    generated_post = await assistant.generate_post(tone=tone, topic_focus=topic_focus)
                    formatted_post = assistant.format_post(generated_post)
                    
                    print("\n✅ Post generated and formatted!")
                    print(assistant.get_post_preview(formatted_post))
                    
                elif choice == "3":
                    max_articles = int(input("Max articles to analyze (default 20): ") or "20")
                    tone = input("Post tone (professional/casual/technical, default: professional): ").strip() or None
                    add_emojis = input("Add emojis? (y/n, default: n): ").strip().lower() == 'y'
                    
                    formatted_post = await assistant.create_complete_post(
                        max_articles=max_articles,
                        tone=tone,
                        add_emojis=add_emojis
                    )
                    
                    print("\n✅ Complete post created!")
                    print(assistant.get_post_preview(formatted_post))
                    
                elif choice == "4":
                    num_variants = int(input("Number of variants to generate (default 3): ") or "3")
                    variants = await assistant.generate_multiple_options(num_variants=num_variants)
                    
                    print(f"\n✅ Generated {len(variants)} post variants:")
                    for i, variant in enumerate(variants, 1):
                        print(f"\n--- Variant {i} (Score: {variant.formatting_score:.2f}) ---")
                        print(f"{variant.content[:200]}...")
                        
                elif choice == "5":
                    summary = assistant.get_trends_summary()
                    if "error" in summary:
                        print(f"\n❌ {summary['error']}")
                    else:
                        print(f"\n📊 Trends Summary:")
                        print(f"• Total articles: {summary['total_articles']}")
                        print(f"• Top keywords: {', '.join(summary['trending_keywords'][:5])}")
                        print(f"• Categories: {', '.join(summary['categories'].keys())}")
                        
                elif choice == "6":
                    preview = assistant.get_post_preview()
                    print(f"\n{preview}")
                    
                elif choice == "7":
                    validation = assistant.validate_post()
                    if "error" in validation:
                        print(f"\n❌ {validation['error']}")
                    else:
                        print(f"\n✅ Validation: {validation['overall_rating']}")
                        print(f"Score: {validation['score']:.2f}")
                        if validation.get('recommendations'):
                            print("Recommendations:")
                            for rec in validation['recommendations']:
                                print(f"• {rec}")
                                
                elif choice == "8":
                    print("\n👋 Goodbye!")
                    break
                    
                else:
                    print("\n❌ Invalid choice. Please try again.")
                    
            except Exception as e:
                logger.error(f"Error in interactive mode: {str(e)}")
                print(f"\n❌ Error: {str(e)}")

if __name__ == "__main__":
    # Validate settings before starting
    if not settings.validate_settings():
        print("❌ Invalid configuration. Please check your .env file and API keys.")
        exit(1)
    
    # Run interactive mode
    asyncio.run(main_interactive())
