"""
Configuration for the Ai-tool v2 backend.
"""
import os
from pathlib import Path
from datetime import timedelta
from dotenv import load_dotenv

# Load .env from the backend directory
env_path = Path(__file__).parent / ".env"
load_dotenv(dotenv_path=env_path)

# Also try loading from current working directory as fallback
load_dotenv()


class Config:
    """Base configuration."""
    
    # Flask
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-key-change-in-production")
    
    # Database
    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL", "sqlite:///skillforge.db")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # JWT
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "jwt-secret-key-change-in-production")
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=24)
    JWT_REFRESH_TOKEN_EXPIRES = timedelta(days=30)
    
    # OpenAI
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
    OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-5-mini")  # Latest model
    
    # AI Generation Limits (LangGraph ReAct Agent)
    MAX_AGENT_STEPS = int(os.getenv("MAX_AGENT_STEPS", "50"))  # Max reasoning steps for agent
    GENERATION_TIMEOUT = int(os.getenv("GENERATION_TIMEOUT", "180"))  # Seconds (agent needs more time for complex questions)
    
    # Assessment
    PASS_PERCENTAGE = 70
    QUESTIONS_PER_LEVEL = 5
    CODE_EXECUTION_TIMEOUT = 10  # seconds (default fallback)
    
    # Level-specific execution timeouts (in seconds)
    # Harder levels get more time for complex algorithms
    LEVEL_TIMEOUTS = {
        "Beginner": 5,        # Simple O(n) algorithms
        "Intermediate1": 10,  # Basic algorithms, simple recursion
        "Intermediate2": 15,  # Multiple data structures, O(n log n)
        "Specialist1": 20,    # Complex algorithms, backtracking
        "Specialist2": 30,    # DP, graphs, O(n²) acceptable
    }
    
    # Level-specific assessment durations (in minutes)
    # Based on expected solve times: Beginner 5-10min, Intermediate 10-20min, Specialist 20-45min per question
    LEVEL_DURATIONS = {
        "Beginner": 30,       # 5 questions × ~6 mins each
        "Intermediate1": 45,  # 5 questions × ~9 mins each
        "Intermediate2": 60,  # 5 questions × ~12 mins each
        "Specialist1": 75,    # 5 questions × ~15 mins each
        "Specialist2": 90,    # 5 questions × ~18 mins each
    }
    
    # Levels
    LEVELS = [
        "Beginner",
        "Intermediate1",
        "Intermediate2",
        "Specialist1",
        "Specialist2"
    ]
    
    # Languages
    LANGUAGES = ["python", "sql"]


class DevelopmentConfig(Config):
    """Development configuration."""
    DEBUG = True
    

class ProductionConfig(Config):
    """Production configuration."""
    DEBUG = False


def get_config():
    """Get configuration based on environment."""
    env = os.getenv("FLASK_ENV", "development")
    if env == "production":
        return ProductionConfig()
    return DevelopmentConfig()

