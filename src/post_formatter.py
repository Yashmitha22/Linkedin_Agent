"""
LinkedIn Post Formatter Module

This module handles formatting and optimizing content specifically 
for LinkedIn's platform requirements and best practices.
"""

import re
import logging
from typing import List, Dict, Optional, Tuple, Any
from datetime import datetime
from dataclasses import dataclass
from dataclasses import dataclass

from config.settings import settings
from src.content_generator import GeneratedPost

# Configure logging
logging.basicConfig(level=getattr(logging, settings.LOG_LEVEL))
logger = logging.getLogger(__name__)

@dataclass
class FormattedPost:
    """Data class for formatted LinkedIn posts"""
    content: str
    hashtags: str
    total_length: int
    line_count: int
    emoji_count: int
    engagement_elements: List[str]
    linkedin_optimized: bool
    formatting_score: float

class PostFormatter:
    """Main class for formatting LinkedIn posts"""
    
    def __init__(self):
        self.max_length = settings.MAX_POST_LENGTH
        self.optimal_length = settings.OPTIMAL_POST_LENGTH
        
    def _clean_content(self, content: str) -> str:
        """Clean and normalize post content"""
        # Remove excessive whitespace
        content = re.sub(r'\s+', ' ', content.strip())
        
        # Fix common punctuation issues
        content = re.sub(r'\s+([,.!?;:])', r'\1', content)
        content = re.sub(r'([.!?])\s*([A-Z])', r'\1 \2', content)
        
        # Ensure proper spacing around dashes
        content = re.sub(r'\s*-\s*', ' - ', content)
        
        return content
    
    def _optimize_line_breaks(self, content: str) -> str:
        """Optimize line breaks for LinkedIn readability"""
        # Split into sentences
        sentences = re.split(r'([.!?]+\s*)', content)
        
        # Reconstruct with optimal line breaks
        formatted_lines = []
        current_line = ""
        
        for i in range(0, len(sentences), 2):
            if i + 1 < len(sentences):
                sentence = sentences[i] + sentences[i + 1]
            else:
                sentence = sentences[i]
            
            sentence = sentence.strip()
            if not sentence:
                continue
            
            # If adding this sentence would make the line too long, start a new line
            if current_line and len(current_line + " " + sentence) > 80:
                formatted_lines.append(current_line.strip())
                current_line = sentence
            else:
                current_line = (current_line + " " + sentence).strip()
        
        if current_line:
            formatted_lines.append(current_line)
        
        # Join with double line breaks for better readability
        return "\n\n".join(formatted_lines)
    
    def _add_linkedin_formatting(self, content: str) -> str:
        """Add LinkedIn-specific formatting elements"""
        lines = content.split('\n')
        formatted_lines = []
        
        for i, line in enumerate(lines):
            line = line.strip()
            if not line:
                formatted_lines.append("")
                continue
            
            # Add emphasis to key phrases
            line = re.sub(r'\b(breakthrough|revolutionary|game-changing|innovative)\b', 
                         r'**\1**', line, flags=re.IGNORECASE)
            
            # Format statistics and numbers
            line = re.sub(r'\b(\d+%|\$\d+[MBK]?|\d+\s*(million|billion))\b', 
                         r'**\1**', line, flags=re.IGNORECASE)
            
            formatted_lines.append(line)
        
        return '\n'.join(formatted_lines)
    
    def _optimize_hashtags(self, hashtags: List[str]) -> str:
        """Format and optimize hashtags for LinkedIn"""
        if not hashtags:
            return ""
        
        # Remove duplicates while preserving order
        seen = set()
        unique_hashtags = []
        for tag in hashtags:
            tag_lower = tag.lower()
            if tag_lower not in seen:
                seen.add(tag_lower)
                unique_hashtags.append(tag)
        
        # Limit to max hashtags
        limited_hashtags = unique_hashtags[:settings.MAX_HASHTAGS]
        
        # Format as a single line
        return " ".join(limited_hashtags)
    
    def _add_engagement_elements(self, content: str) -> Tuple[str, List[str]]:
        """Add elements to boost engagement"""
        engagement_elements = []
        
        # Add strategic line breaks before questions
        content = re.sub(r'([.!])\s*([A-Z][^.!?]*\?)', r'\1\n\n\2', content)
        
        # Identify engagement elements
        if '?' in content:
            engagement_elements.append("question")
        
        if any(phrase in content.lower() for phrase in ['what do you think', 'share your thoughts', 'let me know']):
            engagement_elements.append("call_to_action")
        
        if re.search(r'\*\*.*?\*\*', content):
            engagement_elements.append("bold_text")
        
        if any(word in content.lower() for word in ['you', 'your', 'we', 'us', 'our']):
            engagement_elements.append("personal_pronouns")
        
        return content, engagement_elements
    
    def _calculate_formatting_score(self, formatted_post: FormattedPost) -> float:
        """Calculate formatting quality score"""
        score = 0.0
        
        # Length optimization (30% of score)
        if formatted_post.total_length <= self.optimal_length:
            score += 0.3
        elif formatted_post.total_length <= self.max_length:
            score += 0.2
        else:
            score += 0.1  # Penalty for being too long
        
        # Line breaks optimization (20% of score)
        if 3 <= formatted_post.line_count <= 8:
            score += 0.2
        elif formatted_post.line_count <= 12:
            score += 0.15
        else:
            score += 0.1
        
        # Engagement elements (25% of score)
        engagement_bonus = len(formatted_post.engagement_elements) * 0.05
        score += min(engagement_bonus, 0.25)
        
        # Hashtag optimization (15% of score)
        hashtag_count = len(formatted_post.hashtags.split()) if formatted_post.hashtags else 0
        if 3 <= hashtag_count <= 5:
            score += 0.15
        elif 1 <= hashtag_count <= 7:
            score += 0.1
        else:
            score += 0.05
        
        # LinkedIn best practices (10% of score)
        if formatted_post.linkedin_optimized:
            score += 0.1
        
        return min(score, 1.0)
    
    def format_post(self, generated_post: GeneratedPost, 
                   add_emojis: bool = False,
                   optimize_for_mobile: bool = True) -> FormattedPost:
        """Main method to format a generated post for LinkedIn"""
        
        logger.info("Formatting post for LinkedIn optimization...")
        
        # Start with the generated content
        content = generated_post.content
        
        # Clean content
        content = self._clean_content(content)
        
        # Optimize line breaks
        if optimize_for_mobile:
            content = self._optimize_line_breaks(content)
        
        # Add LinkedIn-specific formatting
        content = self._add_linkedin_formatting(content)
        
        # Add engagement elements
        content, engagement_elements = self._add_engagement_elements(content)
        
        # Format hashtags
        hashtags_str = self._optimize_hashtags(generated_post.hashtags)
        
        # Add minimal emojis if requested
        if add_emojis:
            content = self._add_strategic_emojis(content)
        
        # Create formatted post
        total_content = content
        if hashtags_str:
            total_content = f"{content}\n\n{hashtags_str}"
        
        formatted_post = FormattedPost(
            content=content,
            hashtags=hashtags_str,
            total_length=len(total_content),
            line_count=len(content.split('\n')),
            emoji_count=len(re.findall(r'[\U0001F600-\U0001F64F\U0001F300-\U0001F5FF\U0001F680-\U0001F6FF\U0001F1E0-\U0001F1FF]', content)),
            engagement_elements=engagement_elements,
            linkedin_optimized=True,
            formatting_score=0.0  # Will be calculated
        )
        
        # Calculate formatting score
        formatted_post.formatting_score = self._calculate_formatting_score(formatted_post)
        
        logger.info(f"Post formatted with score: {formatted_post.formatting_score:.2f}")
        return formatted_post
    
    def _add_strategic_emojis(self, content: str) -> str:
        """Add strategic emojis to enhance engagement (sparingly)"""
        # Define context-appropriate emojis
        emoji_map = {
            r'\b(AI|artificial intelligence)\b': '🤖',
            r'\b(breakthrough|innovation)\b': '💡',
            r'\b(data|analytics)\b': '📊',
            r'\b(future|tomorrow)\b': '🚀',
            r'\b(research|study)\b': '🔬',
            r'\b(learning|education)\b': '📚',
            r'\b(question|think)\b': '🤔',
        }
        
        # Add emojis sparingly (max 2 per post)
        emoji_count = 0
        for pattern, emoji in emoji_map.items():
            if emoji_count >= 2:
                break
            if re.search(pattern, content, re.IGNORECASE):
                content = re.sub(pattern, f'{emoji} \\g<0>', content, count=1, flags=re.IGNORECASE)
                emoji_count += 1
        
        return content
    
    def create_post_variants(self, generated_post: GeneratedPost) -> List[FormattedPost]:
        """Create multiple formatting variants of the same post"""
        variants = []
        
        # Variant 1: Standard formatting
        variant1 = self.format_post(generated_post, add_emojis=False, optimize_for_mobile=True)
        variants.append(variant1)
        
        # Variant 2: With emojis
        variant2 = self.format_post(generated_post, add_emojis=True, optimize_for_mobile=True)
        variants.append(variant2)
        
        # Variant 3: Minimal formatting
        variant3 = self.format_post(generated_post, add_emojis=False, optimize_for_mobile=False)
        variants.append(variant3)
        
        # Sort by formatting score
        variants.sort(key=lambda x: x.formatting_score, reverse=True)
        return variants
    
    def get_post_preview(self, formatted_post: FormattedPost) -> str:
        """Generate a preview of how the post will look on LinkedIn"""
        preview = "=" * 50
        preview += "\nLINKEDIN POST PREVIEW\n"
        preview += "=" * 50
        preview += f"\n\n{formatted_post.content}"
        
        if formatted_post.hashtags:
            preview += f"\n\n{formatted_post.hashtags}"
        
        preview += "\n\n" + "=" * 50
        preview += f"\nSTATS:"
        preview += f"\n• Total Length: {formatted_post.total_length} chars"
        preview += f"\n• Lines: {formatted_post.line_count}"
        preview += f"\n• Emojis: {formatted_post.emoji_count}"
        preview += f"\n• Engagement Elements: {', '.join(formatted_post.engagement_elements) if formatted_post.engagement_elements else 'None'}"
        preview += f"\n• Formatting Score: {formatted_post.formatting_score:.2f}/1.00"
        
        if formatted_post.total_length > settings.OPTIMAL_POST_LENGTH:
            preview += f"\n⚠️  Post is {formatted_post.total_length - settings.OPTIMAL_POST_LENGTH} characters over optimal length"
        
        preview += "\n" + "=" * 50
        
        return preview
    
    def validate_post(self, formatted_post: FormattedPost) -> Dict[str, Any]:
        """Validate post against LinkedIn best practices"""
        issues = []
        recommendations = []
        score = formatted_post.formatting_score
        
        # Length validation
        if formatted_post.total_length > settings.MAX_POST_LENGTH:
            issues.append(f"Post exceeds LinkedIn's character limit ({formatted_post.total_length}/{settings.MAX_POST_LENGTH})")
        elif formatted_post.total_length > settings.OPTIMAL_POST_LENGTH:
            recommendations.append(f"Consider shortening post for better engagement ({formatted_post.total_length}/{settings.OPTIMAL_POST_LENGTH} optimal)")
        
        # Engagement validation
        if not formatted_post.engagement_elements:
            recommendations.append("Add a question or call-to-action to boost engagement")
        
        # Hashtag validation
        hashtag_count = len(formatted_post.hashtags.split()) if formatted_post.hashtags else 0
        if hashtag_count == 0:
            recommendations.append("Add 3-5 relevant hashtags to improve discoverability")
        elif hashtag_count > 10:
            issues.append(f"Too many hashtags ({hashtag_count}). LinkedIn recommends 3-5 hashtags")
        
        # Line break validation
        if formatted_post.line_count < 3:
            recommendations.append("Add line breaks to improve readability")
        elif formatted_post.line_count > 15:
            recommendations.append("Consider combining some lines for better flow")
        
        return {
            "valid": len(issues) == 0,
            "score": score,
            "issues": issues,
            "recommendations": recommendations,
            "overall_rating": "Excellent" if score >= 0.8 else "Good" if score >= 0.6 else "Needs Improvement"
        }

# Usage example
def main():
    """Example usage of PostFormatter"""
    from src.content_generator import GeneratedPost
    from datetime import datetime
    
    # Mock generated post
    mock_post = GeneratedPost(
        content="AI breakthrough: New research shows that large language models can now reason about complex problems with unprecedented accuracy. This could revolutionize how we approach automated decision-making. What implications do you see for your industry?",
        hashtags=["#AI", "#MachineLearning", "#Research", "#Innovation", "#Technology"],
        source_articles=["https://example.com/article1"],
        keywords=["AI", "machine learning", "research"],
        tone="professional",
        engagement_score=0.8,
        generated_at=datetime.now()
    )
    
    formatter = PostFormatter()
    
    # Format the post
    formatted_post = formatter.format_post(mock_post, add_emojis=True)
    
    # Show preview
    print(formatter.get_post_preview(formatted_post))
    
    # Validate post
    validation = formatter.validate_post(formatted_post)
    print(f"\nValidation: {validation['overall_rating']}")
    print(f"Score: {validation['score']:.2f}")
    
    if validation['recommendations']:
        print("\nRecommendations:")
        for rec in validation['recommendations']:
            print(f"• {rec}")

if __name__ == "__main__":
    main()
