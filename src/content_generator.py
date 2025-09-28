"""
AI Content Generator Module

This module uses AI APIs (OpenAI/Anthropic) to generate LinkedIn posts
based on scraped AI trends and news.
"""

import logging
import os
from typing import List, Dict, Optional
import openai
import anthropic
from datetime import datetime
import json
import random
from dataclasses import dataclass

from config.settings import settings
from src.trend_scraper import TrendArticle

# Configure logging
logging.basicConfig(level=getattr(logging, settings.LOG_LEVEL))
logger = logging.getLogger(__name__)

@dataclass
class GeneratedPost:
    """Data class for generated LinkedIn posts"""
    content: str
    hashtags: List[str]
    source_articles: List[str]
    keywords: List[str]
    tone: str
    engagement_score: float
    generated_at: datetime

class ContentGenerator:
    """Main class for generating LinkedIn content using AI"""
    
    def __init__(self):
        self.ai_config = settings.get_ai_config()
        self._setup_ai_client()
        
    def _setup_ai_client(self):
        """Initialize AI client based on provider"""
        if self.ai_config["provider"] == "openai":
            self.openai_client = openai.OpenAI(api_key=self.ai_config["api_key"])
            self.anthropic_client = None
        elif self.ai_config["provider"] == "anthropic":
            self.anthropic_client = anthropic.Anthropic(api_key=self.ai_config["api_key"])
            self.openai_client = None
        else:
            raise ValueError(f"Unsupported AI provider: {self.ai_config['provider']}")
    
    def _create_system_prompt(self, tone: str = "professional") -> str:
        """Create system prompt for AI content generation"""
        prompts = {
            "professional": """You are a LinkedIn content expert specializing in AI and technology trends. 
            Create engaging, professional LinkedIn posts that:
            - Start with a compelling hook
            - Provide valuable insights about AI trends
            - Include relevant statistics or data when possible
            - End with a thought-provoking question or call-to-action
            - Use professional but accessible language
            - Are optimized for LinkedIn engagement
            - Stay between 800-1300 characters for optimal reach""",
            
            "casual": """You are a friendly AI enthusiast who creates engaging LinkedIn content.
            Write posts that:
            - Use a conversational, approachable tone
            - Include personal insights and opinions
            - Ask engaging questions to the community
            - Use simple, clear language
            - Add appropriate emojis sparingly
            - Encourage discussion and interaction""",
            
            "technical": """You are a technical AI expert writing for other professionals.
            Create posts that:
            - Dive into technical details and implications
            - Use industry terminology appropriately  
            - Reference research papers and methodologies
            - Discuss technical challenges and breakthroughs
            - Target AI researchers, engineers, and technical leaders
            - Maintain accuracy and technical precision"""
        }
        
        return prompts.get(tone, prompts["professional"])
    
    def _create_content_prompt(self, articles: List[TrendArticle], topic_focus: Optional[str] = None) -> str:
        """Create specific prompt for content generation based on articles"""
        # Select top articles by priority and keywords
        selected_articles = sorted(articles, key=lambda x: (len(x.keywords), x.priority), reverse=True)[:3]
        
        article_summaries = []
        for article in selected_articles:
            summary = f"""
            Title: {article.title}
            Source: {article.source}  
            Keywords: {', '.join(article.keywords)}
            Category: {article.category}
            Content Summary: {article.content[:300]}...
            """
            article_summaries.append(summary)
        
        trending_keywords = []
        for article in selected_articles:
            trending_keywords.extend(article.keywords)
        
        # Get most common keywords
        keyword_counts = {}
        for keyword in trending_keywords:
            keyword_counts[keyword] = keyword_counts.get(keyword, 0) + 1
        
        top_keywords = sorted(keyword_counts.items(), key=lambda x: x[1], reverse=True)[:5]
        top_keywords_list = [kw for kw, count in top_keywords]
        
        prompt = f"""Based on these recent AI trends and news articles, create a compelling LinkedIn post:

TRENDING ARTICLES:
{chr(10).join(article_summaries)}

TOP TRENDING KEYWORDS: {', '.join(top_keywords_list)}

REQUIREMENTS:
- Focus on the most significant trend or development
- Make it relevant to AI professionals and enthusiasts
- Include actionable insights or implications
- Use 2-3 of the trending keywords naturally
- Keep it engaging and shareable
- Length: 800-1300 characters optimal
"""
        
        if topic_focus:
            prompt += f"\n- Focus specifically on: {topic_focus}"
            
        if settings.INCLUDE_CALL_TO_ACTION:
            prompt += "\n- End with an engaging question or call-to-action"
            
        return prompt
    
    async def _generate_with_openai(self, system_prompt: str, content_prompt: str) -> str:
        """Generate content using OpenAI"""
        try:
            if not self.openai_client:
                raise ValueError("OpenAI client not initialized")
                
            response = self.openai_client.chat.completions.create(
                model=self.ai_config["model"],
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": content_prompt}
                ],
                max_tokens=self.ai_config["max_tokens"],
                temperature=self.ai_config["temperature"]
            )
            
            content = response.choices[0].message.content
            return content.strip() if content else ""
            
        except Exception as e:
            logger.error(f"OpenAI generation error: {str(e)}")
            raise
    
    async def _generate_with_anthropic(self, system_prompt: str, content_prompt: str) -> str:
        """Generate content using Anthropic Claude"""
        try:
            if not self.anthropic_client:
                raise ValueError("Anthropic client not initialized")
                
            response = self.anthropic_client.messages.create(
                model=self.ai_config["model"],
                max_tokens=self.ai_config["max_tokens"],
                temperature=self.ai_config["temperature"],
                system=system_prompt,
                messages=[
                    {"role": "user", "content": content_prompt}
                ]
            )
            
            # Handle Anthropic response format - check for TextBlock type
            if response.content and len(response.content) > 0:
                first_block = response.content[0]
                # Check if it's a TextBlock (the main content type from Anthropic)
                if hasattr(first_block, 'text') and hasattr(first_block, 'type') and first_block.type == 'text':
                    return first_block.text.strip()
            return ""
            
        except Exception as e:
            logger.error(f"Anthropic generation error: {str(e)}")
            raise
    
    def _extract_hashtags(self, content: str, articles: List[TrendArticle]) -> List[str]:
        """Extract or generate relevant hashtags"""
        hashtags = set()
        
        # Extract hashtags already in content
        words = content.split()
        for word in words:
            if word.startswith('#') and len(word) > 1:
                hashtags.add(word)
        
        # Generate hashtags from keywords if needed
        if len(hashtags) < settings.MAX_HASHTAGS:
            all_keywords = []
            for article in articles:
                all_keywords.extend(article.keywords)
            
            # Convert keywords to hashtags
            for keyword in set(all_keywords):
                if len(hashtags) >= settings.MAX_HASHTAGS:
                    break
                    
                # Clean keyword for hashtag
                hashtag = keyword.replace(' ', '').replace('-', '')
                if len(hashtag) > 2:
                    hashtags.add(f"#{hashtag}")
        
        # Add common AI hashtags if space allows
        common_ai_hashtags = ["#AI", "#MachineLearning", "#ArtificialIntelligence", "#Tech", "#Innovation"]
        for hashtag in common_ai_hashtags:
            if len(hashtags) >= settings.MAX_HASHTAGS:
                break
            if hashtag not in hashtags:
                hashtags.add(hashtag)
        
        return list(hashtags)[:settings.MAX_HASHTAGS]
    
    def _calculate_engagement_score(self, content: str, hashtags: List[str]) -> float:
        """Calculate predicted engagement score based on content characteristics"""
        score = 0.0
        
        # Length scoring (1300 chars is optimal)
        length = len(content)
        if 800 <= length <= 1300:
            score += 0.3
        elif 500 <= length < 800 or 1300 < length <= 1800:
            score += 0.2
        else:
            score += 0.1
        
        # Question/CTA scoring
        if '?' in content or any(cta in content.lower() for cta in ['what do you think', 'share your', 'let me know', 'comment below']):
            score += 0.2
        
        # Hashtag scoring
        if 3 <= len(hashtags) <= 5:
            score += 0.2
        elif 1 <= len(hashtags) <= 2 or 6 <= len(hashtags) <= 8:
            score += 0.1
        
        # Engagement words scoring
        engagement_words = ['breakthrough', 'revolutionary', 'game-changing', 'innovative', 'exciting', 'amazing', 'incredible']
        if any(word in content.lower() for word in engagement_words):
            score += 0.1
        
        # Personal touch scoring
        personal_words = ['I believe', 'in my opinion', 'I think', 'my experience', 'I noticed']
        if any(phrase in content.lower() for phrase in personal_words):
            score += 0.1
        
        # Data/statistics scoring
        if any(char.isdigit() for char in content) and ('%' in content or 'million' in content or 'billion' in content):
            score += 0.1
        
        return min(score, 1.0)  # Cap at 1.0
    
    async def generate_post(self, 
                          articles: List[TrendArticle], 
                          tone: Optional[str] = None,
                          topic_focus: Optional[str] = None,
                          custom_prompt: Optional[str] = None) -> GeneratedPost:
        """Generate a LinkedIn post based on trend articles"""
        
        if not articles:
            raise ValueError("No articles provided for content generation")
        
        tone = tone or settings.POST_TONE
        logger.info(f"Generating LinkedIn post with tone: {tone}")
        
        # Create prompts
        system_prompt = self._create_system_prompt(tone)
        
        if custom_prompt:
            content_prompt = custom_prompt
        else:
            content_prompt = self._create_content_prompt(articles, topic_focus)
        
        # Generate content using selected AI provider
        try:
            if self.ai_config["provider"] == "openai":
                content = await self._generate_with_openai(system_prompt, content_prompt)
            elif self.ai_config["provider"] == "anthropic":
                content = await self._generate_with_anthropic(system_prompt, content_prompt)
            else:
                raise ValueError(f"Unsupported AI provider: {self.ai_config['provider']}")
            
            # Extract hashtags
            hashtags = []
            if settings.INCLUDE_HASHTAGS:
                hashtags = self._extract_hashtags(content, articles)
            
            # Create final post
            post = GeneratedPost(
                content=content,
                hashtags=hashtags,
                source_articles=[article.url for article in articles[:3]],
                keywords=[kw for article in articles for kw in article.keywords],
                tone=tone,
                engagement_score=self._calculate_engagement_score(content, hashtags),
                generated_at=datetime.now()
            )
            
            logger.info(f"Generated post with engagement score: {post.engagement_score:.2f}")
            return post
            
        except Exception as e:
            logger.error(f"Content generation failed: {str(e)}")
            raise
    
    async def generate_multiple_variants(self, 
                                       articles: List[TrendArticle], 
                                       num_variants: int = 3,
                                       tone: Optional[str] = None) -> List[GeneratedPost]:
        """Generate multiple post variants for A/B testing"""
        variants = []
        
        tones = [tone] if tone else ["professional", "casual", "technical"]
        
        for i in range(num_variants):
            try:
                variant_tone = tones[i % len(tones)]
                post = await self.generate_post(articles, tone=variant_tone)
                variants.append(post)
                
            except Exception as e:
                logger.error(f"Failed to generate variant {i+1}: {str(e)}")
                continue
        
        # Sort by engagement score
        variants.sort(key=lambda x: x.engagement_score, reverse=True)
        return variants
    
    def save_post(self, post: GeneratedPost, filename: Optional[str] = None) -> str:
        """Save generated post to file"""
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"linkedin_post_{timestamp}.json"
        
        post_data = {
            "content": post.content,
            "hashtags": post.hashtags,
            "source_articles": post.source_articles,
            "keywords": list(set(post.keywords)),  # Remove duplicates
            "tone": post.tone,
            "engagement_score": post.engagement_score,
            "generated_at": post.generated_at.isoformat(),
            "character_count": len(post.content)
        }
        
        filepath = os.path.join("data", filename)
        os.makedirs("data", exist_ok=True)
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(post_data, f, indent=2, ensure_ascii=False)
        
        logger.info(f"Post saved to {filepath}")
        return filepath

# Usage example
async def main():
    """Example usage of ContentGenerator"""
    from src.trend_scraper import TrendScraper
    
    # Mock articles for testing
    mock_articles = [
        TrendArticle(
            title="OpenAI Announces GPT-5 with Revolutionary Capabilities",
            url="https://example.com/gpt5",
            source="TechCrunch",
            content="OpenAI has announced GPT-5, featuring advanced reasoning capabilities...",
            published_date=datetime.now(),
            keywords=["GPT", "OpenAI", "Large Language Models", "AI"],
            category="product_launch",
            priority=1,
            hash_id="abc123"
        )
    ]
    
    generator = ContentGenerator()
    post = await generator.generate_post(mock_articles)
    
    print("Generated LinkedIn Post:")
    print(post.content)
    print(f"\nHashtags: {' '.join(post.hashtags)}")
    print(f"Engagement Score: {post.engagement_score:.2f}")

if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
