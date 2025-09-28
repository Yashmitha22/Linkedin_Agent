"""
LinkedIn AI Personal Assistant - Main Entry Point

This is the main script to run the LinkedIn AI Personal Assistant.
It provides both CLI and programmatic interfaces.
"""

import asyncio
import sys
import os
from pathlib import Path

# Add src directory to path for imports
sys.path.insert(0, str(Path(__file__).parent / "src"))
sys.path.insert(0, str(Path(__file__).parent))

from src.linkedin_assistant import LinkedInAssistant, main_interactive
from config.settings import settings

def print_banner():
    """Print application banner"""
    banner = """
╔═══════════════════════════════════════════════════════════════╗
║                 LinkedIn AI Personal Assistant                ║
║                                                               ║
║  🤖 Automatically generates LinkedIn posts from AI trends    ║
║  📊 Scrapes latest AI news and developments                  ║
║  ✨ AI-powered content generation                            ║
║  📱 LinkedIn-optimized formatting                            ║
╚═══════════════════════════════════════════════════════════════╝
    """
    print(banner)

async def quick_demo():
    """Run a quick demonstration of the assistant"""
    print("🚀 Running Quick Demo...\n")
    
    try:
        async with LinkedInAssistant() as assistant:
            # Create a complete post
            formatted_post = await assistant.create_complete_post(
                max_articles=10,
                tone="professional",
                add_emojis=False
            )
            
            # Show the result
            print("✅ Demo post generated successfully!")
            print(assistant.get_post_preview(formatted_post))
            
            # Show validation
            validation = assistant.validate_post(formatted_post)
            print(f"\n📊 Post Quality: {validation['overall_rating']} (Score: {validation['score']:.2f})")
            
    except Exception as e:
        print(f"❌ Demo failed: {str(e)}")
        print("Please check your configuration and API keys.")

def check_setup():
    """Check if the application is properly set up"""
    issues = []
    
    # Check API keys
    if not settings.OPENAI_API_KEY and not settings.ANTHROPIC_API_KEY:
        issues.append("No AI API keys found. Please set OPENAI_API_KEY or ANTHROPIC_API_KEY in your .env file")
    
    # Check directories
    required_dirs = [settings.TRENDS_DATA_DIR, settings.LOGS_DIR, "data/posts"]
    for dir_path in required_dirs:
        if not os.path.exists(dir_path):
            try:
                os.makedirs(dir_path, exist_ok=True)
            except Exception as e:
                issues.append(f"Cannot create directory {dir_path}: {str(e)}")
    
    # Check configuration files
    config_files = ["config/sources.yaml", "config/settings.py"]
    for config_file in config_files:
        if not os.path.exists(config_file):
            issues.append(f"Missing configuration file: {config_file}")
    
    return issues

def print_help():
    """Print help information"""
    help_text = """
Usage: python main.py [OPTION]

Options:
  --demo, -d      Run a quick demonstration
  --interactive   Start interactive CLI mode (default)
  --help, -h      Show this help message
  --setup         Check setup and configuration
  --version       Show version information

Examples:
  python main.py              # Start interactive mode
  python main.py --demo       # Run quick demo
  python main.py --setup      # Check configuration

Configuration:
  Create a .env file in the project root with:
    OPENAI_API_KEY=your_openai_key_here
    ANTHROPIC_API_KEY=your_anthropic_key_here
    AI_PROVIDER=openai  # or 'anthropic'

For more information, see README.md
    """
    print(help_text)

async def main():
    """Main entry point"""
    print_banner()
    
    # Parse command line arguments
    args = sys.argv[1:]
    
    if "--help" in args or "-h" in args:
        print_help()
        return
    
    if "--version" in args:
        print("LinkedIn AI Personal Assistant v1.0.0")
        return
    
    if "--setup" in args:
        print("🔧 Checking setup...\n")
        issues = check_setup()
        if issues:
            print("❌ Setup issues found:")
            for issue in issues:
                print(f"  • {issue}")
            print("\nPlease fix these issues before running the assistant.")
        else:
            print("✅ Setup looks good! You're ready to go.")
        return
    
    # Check basic setup
    setup_issues = check_setup()
    if setup_issues:
        print("❌ Setup issues found:")
        for issue in setup_issues:
            print(f"  • {issue}")
        print("\nRun 'python main.py --setup' for more details.")
        return
    
    # Validate settings
    if not settings.validate_settings():
        print("❌ Configuration invalid. Please check your .env file and API keys.")
        print("Run 'python main.py --setup' to diagnose issues.")
        return
    
    if "--demo" in args or "-d" in args:
        await quick_demo()
    else:
        # Default: interactive mode
        print("Starting interactive mode...\n")
        await main_interactive()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n👋 Thanks for using LinkedIn AI Personal Assistant!")
    except Exception as e:
        print(f"\n❌ Unexpected error: {str(e)}")
        sys.exit(1)
