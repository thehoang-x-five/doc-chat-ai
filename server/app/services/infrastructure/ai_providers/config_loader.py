"""
Configuration loader for AI providers
"""
import logging
from typing import Dict, List
from pathlib import Path
from app.core.config import settings
from app.models.enums import ProviderConfig, ProviderName

logger = logging.getLogger(__name__)


class AIProviderConfigLoader:
    """Loads and validates AI provider configurations"""
    
    @staticmethod
    def load_provider_configs() -> List[ProviderConfig]:
        """
        Load non-key provider configurations.

        Cloud API keys are user-owned and loaded request-by-request from the
        encrypted API-key store. They are deliberately not read from .env.
        
        Returns:
            List of ProviderConfig objects sorted by priority
        """
        configs = []
        
        # Parse priority string (e.g., "cloudcode:0,groq:1,deepseek:2,gemini:3")
        priorities = AIProviderConfigLoader._parse_priorities(settings.AI_PROVIDER_PRIORITY)
        
        # Load Cloud Code config (FREE Claude/Gemini - STRONGEST)
        # Cloud Code doesn't need API key - uses OAuth accounts from storage
        cloudcode_accounts_dir = Path(settings.STORAGE_DIR) / "cloudcode_accounts"
        if cloudcode_accounts_dir.exists() and any(cloudcode_accounts_dir.glob("*.json")):
            configs.append(ProviderConfig(
                name=ProviderName.CLOUDCODE,
                enabled=True,
                api_key="",  # Not needed
                base_url="",  # Not needed
                model=settings.CLOUDCODE_MODEL,
                vision_model=settings.CLOUDCODE_VISION_MODEL,
                priority=priorities.get(ProviderName.CLOUDCODE, 50),
                timeout_seconds=settings.AI_ENHANCEMENT_TIMEOUT,
                max_retries=settings.AI_ENHANCEMENT_MAX_RETRIES
            ))
            logger.info(f"Loaded Cloud Code provider config with priority {priorities.get(ProviderName.CLOUDCODE, 50)}")
        else:
            logger.info("Cloud Code accounts not found, skipping (add via /api/v1/cloudcode/accounts)")
        
        # Sort by priority (lower number = higher priority)
        configs.sort(key=lambda x: x.priority)
        
        logger.info(f"Loaded {len(configs)} provider configurations")
        return configs
    
    @staticmethod
    def _parse_priorities(priority_string: str) -> Dict[str, int]:
        """
        Parse priority string into dict
        
        Args:
            priority_string: String like "groq:1,deepseek:2,gemini:3"
            
        Returns:
            Dict mapping provider name to priority number
        """
        priorities = {}
        
        try:
            for pair in priority_string.split(','):
                pair = pair.strip()
                if ':' in pair:
                    name, priority = pair.split(':')
                    priorities[name.strip()] = int(priority.strip())
        except Exception as e:
            logger.error(f"Error parsing provider priorities: {e}")
            # Return defaults - Cloud Code first (strongest & free)
            return {
                ProviderName.CLOUDCODE: 0,
                ProviderName.GROQ: 1,
                ProviderName.DEEPSEEK: 2,
                ProviderName.GEMINI: 3,
            }
        
        return priorities
    
    @staticmethod
    def validate_config(config: ProviderConfig) -> bool:
        """
        Validate a provider configuration
        
        Args:
            config: ProviderConfig to validate
            
        Returns:
            True if valid, False otherwise
        """
        # Check required fields
        if not config.name:
            logger.warning(f"Provider config missing name")
            return False
        
        # Cloud Code doesn't need base_url or api_key
        if config.name == ProviderName.CLOUDCODE:
            if not config.model:
                logger.warning(f"Provider {config.name} missing model")
                return False
            logger.debug(f"Provider {config.name} configuration is valid (Cloud Code)")
            return True
        
        if not config.base_url:
            logger.warning(f"Provider {config.name} missing base_url")
            return False
        
        if not config.model:
            logger.warning(f"Provider {config.name} missing model")
            return False
        
        # Check API key for cloud providers
        if config.name in [ProviderName.GROQ, ProviderName.DEEPSEEK, ProviderName.GEMINI]:
            if not config.api_key:
                logger.warning(f"Provider {config.name} missing API key")
                return False
        
        logger.debug(f"Provider {config.name} configuration is valid")
        return True
