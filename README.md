# LinkedIn AI Personal Assistant

A Python-based personal assistant that automatically generates LinkedIn posts based on current AI trends and developments.

## Features

- **AI Trend Monitoring**: Scrapes latest AI news and trends from multiple sources
- **Content Generation**: Uses AI to create engaging LinkedIn posts
- **Post Formatting**: Formats content specifically for LinkedIn's best practices
- **Trend Analysis**: Analyzes trending topics in the AI space
- **Customizable**: Easy to configure sources and content style

## Setup

1. **Clone and Setup Environment**:
   ```bash
   cd d:\Linkedin_Agent
   python -m venv venv
   venv\Scripts\activate  # On Windows
   pip install -r requirements.txt
   ```

2. **Environment Configuration**:
   Create a `.env` file in the root directory:
   ```
   OPENAI_API_KEY=your_openai_api_key_here
   ANTHROPIC_API_KEY=your_anthropic_api_key_here
   ```

3. **Run the Assistant**:
   ```bash
   python main.py
   ```

## Project Structure

```
Linkedin_Agent/
├── main.py                 # Main application entry point
├── config/
│   ├── __init__.py
│   ├── settings.py         # Configuration settings
│   └── sources.yaml        # AI news sources configuration
├── src/
│   ├── __init__.py
│   ├── trend_scraper.py    # Web scraping for AI trends
│   ├── content_generator.py # AI-powered content generation
│   ├── post_formatter.py   # LinkedIn post formatting
│   └── linkedin_assistant.py # Main assistant logic
├── data/
│   └── trends/             # Cached trend data
├── logs/                   # Application logs
├── requirements.txt        # Python dependencies
├── .env.example           # Environment variables template
└── README.md             # This file
```

## Usage

### Basic Usage
```python
from src.linkedin_assistant import LinkedInAssistant

assistant = LinkedInAssistant()
post = assistant.generate_post()
print(post)
```

### Advanced Configuration
The assistant can be configured through `config/settings.py` to:
- Change AI content generation providers
- Modify trend sources
- Adjust post style and tone
- Set posting frequency

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## License

MIT License - see LICENSE file for details
