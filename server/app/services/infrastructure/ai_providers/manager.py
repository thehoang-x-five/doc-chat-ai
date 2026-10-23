"""
AI Provider Manager
Manages multiple AI providers with automatic fallback and quota detection
"""
import logging
import time
from contextvars import ContextVar
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, AsyncGenerator
import anyio
from app.services.infrastructure.ai_providers.base_provider import (
    BaseAIProvider,
    ProviderException,
    QuotaExceededException,
    RateLimitException
)
from app.services.infrastructure.ai_providers.config_loader import AIProviderConfigLoader
from app.services.infrastructure.ai_providers.groq import GroqProvider
from app.services.infrastructure.ai_providers.cloudflare import CloudflareProvider, CLOUDFLARE_MODELS, cloudflare_base_url
from app.services.infrastructure.ai_providers.openrouter import OpenRouterProvider, FREE_MODEL
from app.services.infrastructure.ai_providers.gemini import GeminiProvider
from app.services.infrastructure.ai_providers.cloudcode import CloudCodeProvider
from app.models.enums import ProviderConfig, ProviderStatus, EnhancementResult, ProviderName

logger = logging.getLogger(__name__)

current_user_id: ContextVar[Optional[str]] = ContextVar("current_user_id", default=None)
current_provider_used: ContextVar[Optional[str]] = ContextVar("current_provider_used", default=None)
current_model_used: ContextVar[Optional[str]] = ContextVar("current_model_used", default=None)
current_generation_usage: ContextVar[Optional[dict[str, int | str]]] = ContextVar(
    "current_generation_usage",
    default=None,
)


def reset_generation_usage() -> None:
    """Clear request usage without breaking a ContextVar shared capture slot."""
    slot = current_generation_usage.get()
    if slot is None:
        current_generation_usage.set(None)
    else:
        slot.clear()


def record_generation_usage(*, input_tokens: int, output_tokens: int) -> None:
    """Record provider counters in-place so asyncio.wait_for callers can read them."""
    payload: dict[str, int | str] = {
        "input_tokens": int(input_tokens),
        "output_tokens": int(output_tokens),
        "source": "provider",
    }
    slot = current_generation_usage.get()
    if slot is None:
        current_generation_usage.set(payload)
    else:
        slot.clear()
        slot.update(payload)
TEXT_PROVIDER_NAMES = {
    ProviderName.CLOUDCODE,
    ProviderName.GROQ,
    ProviderName.CLOUDFLARE,
    ProviderName.GEMINI,
    ProviderName.OPENROUTER,
}
USER_CONFIGURED_PROVIDER_NAMES = {
    ProviderName.GROQ,
    ProviderName.CLOUDFLARE,
    ProviderName.GEMINI,
    ProviderName.OPENROUTER,
}
USER_PROVIDER_PRIORITY = (
    ProviderName.CLOUDFLARE,
    ProviderName.GEMINI,
    ProviderName.GROQ,
    ProviderName.OPENROUTER,
)
AUTO_PROVIDER_DEADLINE_SECONDS = 90.0


async def _record_observed_model_result(provider_name, model, user_id, error=None):
    if provider_name not in USER_CONFIGURED_PROVIDER_NAMES or not model or not user_id:
        return
    from app.services.infrastructure.ai_providers.provider_availability import (
        classify_model_runtime_error,
        record_model_runtime_status,
    )

    status = classify_model_runtime_error(error) if error is not None else "available"
    if status is None and isinstance(error, QuotaExceededException):
        status = "no_quota"
    if status is not None:
        await record_model_runtime_status(str(user_id), provider_name.value, model, status)


def normalize_requested_model(model: Optional[str]) -> Optional[str]:
    """Normalize Auto while preserving strict explicit model selections."""
    if model is None:
        return None
    normalized = model.strip()
    return None if normalized.casefold() == "auto" else normalized or None


async def _select_cloudflare_model(requested: Optional[str], user_id: Optional[str], messages=None) -> str:
    from app.core.config import settings
    from app.services.infrastructure.ai_providers.provider_availability import get_provider_probe

    if not user_id:
        raise ProviderException("Cloudflare requires a user-owned Account ID and token")
    probe = await get_provider_probe(str(user_id), "cloudflare")
    if probe.status != "listed":
        raise ProviderException("Cloudflare model access could not be checked")
    if requested:
        if requested not in probe.model_ids or requested not in CLOUDFLARE_MODELS:
            raise ProviderException("Requested Cloudflare model is not reported by the connected account")
        return requested
    preferred = settings.CLOUDFLARE_MODEL
    if messages:
        from app.services.infrastructure.ai_providers.cloudcode_provider_service import _auto_task_profile
        profile = _auto_task_profile(messages, "text")
        if profile.tier == "capable":
            preferred = "@cf/openai/gpt-oss-20b"
        elif profile.task == "document" or profile.tier == "fast":
            preferred = "@cf/zai-org/glm-4.7-flash"
    for candidate in (preferred, settings.CLOUDFLARE_MODEL, *CLOUDFLARE_MODELS):
        if candidate in CLOUDFLARE_MODELS and candidate in probe.model_ids:
            return candidate
    raise ProviderException("Cloudflare account reports no supported text model")


class AIProviderManager:
    """
    Manages multiple AI providers with automatic fallback and quota detection
    """
    
    def __init__(self):
        """Initialize provider manager"""
        self.providers: Dict[str, BaseAIProvider] = {}
        self.provider_configs: List[ProviderConfig] = []
        self.provider_statuses: Dict[str, ProviderStatus] = {}
        self.cached_provider: Optional[str] = None
        # Don't force health check on startup - trust API keys are valid
        self.last_health_check = datetime.now()
        
        # Load configurations and initialize providers
        self._load_providers()
        logger.info(f"Initialized AI Provider Manager with {len(self.providers)} providers")
    
    def _load_providers(self):
        """Load and initialize all configured providers"""
        self.provider_configs = AIProviderConfigLoader.load_provider_configs()
        
        for config in self.provider_configs:
            if not AIProviderConfigLoader.validate_config(config):
                logger.warning(f"Skipping invalid config for {config.name}")
                continue
            
            try:
                provider = self._create_provider(config)
                if provider:
                    self.providers[config.name] = provider
                    self.provider_statuses[config.name] = ProviderStatus(
                        name=config.name,
                        available=True,  # Will be checked in health check
                        last_check=datetime.now(),
                        supports_vision=provider.supports_vision()
                    )
                    logger.info(f"Loaded provider: {config.name}")
            except Exception as e:
                logger.error(f"Failed to initialize provider {config.name}: {e}")
                self.provider_statuses[config.name] = ProviderStatus(
                    name=config.name,
                    available=False,
                    last_check=datetime.now(),
                    error_message=str(e),
                    supports_vision=False
                )
    
    def _create_provider(self, config: ProviderConfig) -> Optional[BaseAIProvider]:
        """
        Create provider instance from config
        
        Args:
            config: Provider configuration
            
        Returns:
            Provider instance or None if creation fails
        """
        try:
            if config.name == ProviderName.CLOUDCODE:
                from app.core.config import settings
                return CloudCodeProvider(
                    api_key="",
                    base_url="",
                    model=config.model,
                    vision_model=config.vision_model,
                    accounts_dir=str(Path(settings.STORAGE_DIR) / "cloudcode_accounts"),
                )
            elif config.name == ProviderName.GROQ:
                return GroqProvider(
                    api_key=config.api_key,
                    base_url=config.base_url,
                    model=config.model,
                    vision_model=config.vision_model
                )
            elif config.name == ProviderName.CLOUDFLARE:
                return CloudflareProvider(
                    api_key=config.api_key,
                    base_url=config.base_url,
                    model=config.model,
                    vision_model=config.vision_model
                )
            elif config.name == ProviderName.GEMINI:
                return GeminiProvider(
                    api_key=config.api_key,
                    base_url=config.base_url,
                    model=config.model,
                    vision_model=config.vision_model
                )
            elif config.name == ProviderName.OPENROUTER:
                return OpenRouterProvider(api_key=config.api_key)
            else:
                logger.error(f"Unknown provider type: {config.name}")
                return None
        except Exception as e:
            logger.error(f"Error creating provider {config.name}: {e}")
            return None

    def _get_default_base_url(self, provider_name: str) -> str:
        from app.core.config import settings
        if provider_name == ProviderName.GROQ:
            return settings.GROQ_BASE_URL if hasattr(settings, 'GROQ_BASE_URL') else "https://api.groq.com/openai/v1"
        elif provider_name == ProviderName.GEMINI:
            return settings.GEMINI_BASE_URL if hasattr(settings, 'GEMINI_BASE_URL') else "https://generativelanguage.googleapis.com/v1beta"
        return ""

    def _get_default_model(self, provider_name: str) -> str:
        from app.core.config import settings
        if provider_name == ProviderName.GROQ:
            return settings.GROQ_MODEL if hasattr(settings, 'GROQ_MODEL') else "openai/gpt-oss-120b"
        elif provider_name == ProviderName.CLOUDFLARE:
            return settings.CLOUDFLARE_MODEL
        elif provider_name == ProviderName.GEMINI:
            return settings.GEMINI_MODEL if hasattr(settings, 'GEMINI_MODEL') else "gemini-3.6-flash"
        elif provider_name == ProviderName.OPENROUTER:
            return FREE_MODEL
        return ""

    def _get_default_vision_model(self, provider_name: str) -> Optional[str]:
        from app.core.config import settings
        if provider_name == ProviderName.GROQ:
            return settings.GROQ_VISION_MODEL if hasattr(settings, 'GROQ_VISION_MODEL') else "qwen/qwen3.8-27b"
        elif provider_name == ProviderName.GEMINI:
            return settings.GEMINI_MODEL if hasattr(settings, 'GEMINI_MODEL') else "gemini-3.6-flash"
        return None

    def _get_provider_for_request(self, provider_name: str, user_id: Optional[str] = None):
        """
        Get provider for the current request.
        If the user has a custom API key configured, returns a temporary request-scoped provider.
        Otherwise, returns the global provider instance.
        """
        if not user_id:
            user_id = current_user_id.get()
            
        if user_id:
            try:
                from app.services.auth.user_api_key_store import get_user_api_key, get_user_provider_credentials
                account_id = ""
                if provider_name == ProviderName.CLOUDFLARE:
                    user_key, account_id = get_user_provider_credentials(str(user_id), provider_name)
                else:
                    user_key = get_user_api_key(str(user_id), provider_name)
                
                if user_key:
                    logger.info(f"User {user_id} has custom API key for provider {provider_name}, creating temporary provider")
                    # Find original config to clone settings (model, vision_model, etc.)
                    original_config = None
                    for cfg in self.provider_configs:
                        if cfg.name == provider_name:
                            original_config = cfg
                            break
                    
                    if not original_config:
                        # Fallback to creating a default config
                        from app.models.enums import ProviderConfig
                        from app.core.config import settings
                        original_config = ProviderConfig(
                            name=provider_name,
                            enabled=True,
                            api_key=user_key,
                            base_url=self._get_default_base_url(provider_name),
                            model=self._get_default_model(provider_name),
                            vision_model=self._get_default_vision_model(provider_name),
                            priority=10,
                            timeout_seconds=settings.AI_ENHANCEMENT_TIMEOUT,
                            max_retries=settings.AI_ENHANCEMENT_MAX_RETRIES
                        )
                    
                    # Clone and update API key
                    import copy
                    temp_config = copy.deepcopy(original_config)
                    temp_config.api_key = user_key
                    if provider_name == ProviderName.CLOUDFLARE:
                        temp_config.base_url = cloudflare_base_url(account_id)
                    
                    # Create temporary provider
                    temp_provider = self._create_provider(temp_config)
                    if temp_provider:
                        return temp_provider, True  # (provider, is_temporary)
            except Exception as e:
                logger.error(f"Error getting temporary provider for user {user_id}: {e}")

            if provider_name in USER_CONFIGURED_PROVIDER_NAMES:
                logger.warning(
                    "Provider %s requires a user-configured API key; system env key is ignored for user %s",
                    provider_name,
                    user_id,
                )
                return None, False
                    
        # Return global instance
        provider = self.providers.get(provider_name)
        return provider, False  # (provider, is_temporary)

    async def enhance_text(
        self,
        text: str,
        document_type: str = "general",
        image_data: Optional[bytes] = None,
        target_language: str = "auto"
    ) -> EnhancementResult:
        """
        Enhance OCR text using available providers with automatic fallback
        
        Args:
            text: Original OCR text to enhance
            document_type: Type of document (general, code, invoice, etc.)
            image_data: Optional image data for vision-based enhancement
            target_language: Target language (auto, vi, en, etc.)
            
        Returns:
            EnhancementResult with original and enhanced text
        """
        start_time = time.time()
        
        # Check provider health periodically
        await self._periodic_health_check()
        
        # Get ordered list of available providers
        available_providers = self._get_available_providers()
        
        if not available_providers:
            logger.warning("No available providers for text enhancement")
            return EnhancementResult(
                original_text=text,
                enhanced_text=text,
                provider_used="none",
                model_used="none",
                processing_time_ms=int((time.time() - start_time) * 1000),
                error="No available providers"
            )
        
        # Try cached provider first if available
        if self.cached_provider and self.cached_provider in available_providers:
            available_providers.remove(self.cached_provider)
            available_providers.insert(0, self.cached_provider)
        
        last_error = None
        fallback_occurred = False
        
        for provider_name in available_providers:
            provider = None
            is_temp = False
            try:
                provider, is_temp = self._get_provider_for_request(provider_name)
                if not provider:
                    continue
                    
                logger.info(f"Attempting text enhancement with {provider_name}")
                
                # Create enhancement prompt with language support
                prompt = self._create_enhancement_prompt(text, document_type, target_language)
                messages = [{"role": "user", "content": prompt}]
                
                # Use vision if available and image provided
                if image_data and provider.supports_vision():
                    logger.debug(f"Using vision enhancement with {provider_name}")
                    vision_prompt = self._create_vision_prompt(target_language)
                    enhanced_text = await provider.vision_completion(
                        vision_prompt,
                        image_data
                    )
                else:
                    enhanced_text = await provider.chat_completion(messages)
                
                # Validate response
                if not enhanced_text or len(enhanced_text.strip()) == 0:
                    raise ProviderException("Empty response from provider")
                
                # For Vietnamese, validate that tone marks were added
                if target_language == "vi":
                    # Check if enhanced text has Vietnamese tone marks
                    vietnamese_chars = set('àáảãạăằắẳẵặâầấẩẫậèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵđ')
                    has_tones = any(c in vietnamese_chars for c in enhanced_text.lower())
                    
                    if not has_tones and len(enhanced_text) > 20:
                        # Text is long enough but has no tones - might be a problem
                        logger.warning(f"Provider {provider_name} returned Vietnamese text without tone marks, trying next provider")
                        last_error = "No Vietnamese tone marks detected"
                        fallback_occurred = True
                        continue
                
                # Success - cache this provider
                self.cached_provider = provider_name
                processing_time = int((time.time() - start_time) * 1000)
                
                logger.info(f"Text enhancement successful with {provider_name} in {processing_time}ms")
                
                return EnhancementResult(
                    original_text=text,
                    enhanced_text=enhanced_text.strip(),
                    provider_used=provider_name,
                    model_used=provider.model,
                    processing_time_ms=processing_time,
                    improvements=self._detect_improvements(text, enhanced_text),
                    fallback_occurred=fallback_occurred
                )
                
            except QuotaExceededException as e:
                logger.warning(f"Provider {provider_name} quota exceeded: {e}")
                self._mark_provider_quota_exceeded(provider_name, str(e))
                last_error = str(e)
                fallback_occurred = True
                continue
                
            except RateLimitException as e:
                logger.warning(f"Provider {provider_name} rate limited: {e}")
                self._mark_provider_rate_limited(provider_name, str(e))
                last_error = str(e)
                fallback_occurred = True
                continue
                
            except Exception as e:
                logger.error(f"Provider {provider_name} failed: {e}")
                self._mark_provider_error(provider_name, str(e))
                last_error = str(e)
                fallback_occurred = True
                continue
            finally:
                if is_temp and provider:
                    await provider.close()
        
        # All providers failed - return original text
        processing_time = int((time.time() - start_time) * 1000)
        logger.error(f"All providers failed for text enhancement. Last error: {last_error}")
        
        return EnhancementResult(
            original_text=text,
            enhanced_text=text,  # Return original text as fallback
            provider_used="none",
            model_used="none",
            processing_time_ms=processing_time,
            fallback_occurred=True,
            error=f"All providers failed. Last error: {last_error}"
        )

    def get_specific_provider(self, model_id: str, user_id: Optional[str] = None) -> Optional[str]:
        """
        Get provider that serves the specific model_id.
        
        Args:
            model_id: The exact model ID requested by the user.
            
        Returns:
            Provider name if found and available, else None
            
        Raises:
            QuotaExceededException: If the specific provider has exceeded quota
        """
        from app.services.infrastructure.ai_providers.cloudcode_provider_service import RETIRED_CLOUDCODE_MODEL_IDS

        if model_id in RETIRED_CLOUDCODE_MODEL_IDS:
            return None
        model_map = {
            **{model: ProviderName.CLOUDFLARE for model in CLOUDFLARE_MODELS},
            "gemini-3.6-flash": ProviderName.GEMINI,
            "openai/gpt-oss-120b": ProviderName.GROQ,
            "qwen/qwen3.8-27b": ProviderName.GROQ,
            FREE_MODEL: ProviderName.OPENROUTER,
        }

        # Check direct provider match (if model_id is actually provider name)
        if model_id in [ProviderName.CLOUDCODE, ProviderName.GROQ, ProviderName.CLOUDFLARE, ProviderName.GEMINI, ProviderName.OPENROUTER]:
             provider_name = model_id
        else:
            # Check mapping
            provider_name = model_map.get(model_id)
            
            # If not mapped, iterate configs to find matching model
            if not provider_name:
                for config in self.provider_configs:
                    if config.model == model_id:
                        provider_name = config.name
                        break
            if not provider_name:
                from app.services.infrastructure.ai_providers.cloudcode_provider_service import (
                    MODEL_PRIORITY,
                    MODEL_ROUTES,
                )
                if model_id in MODEL_PRIORITY or model_id in MODEL_ROUTES:
                    provider_name = ProviderName.CLOUDCODE
        
        # Check if user has custom keys or provider is globally instantiated
        user_id = user_id or current_user_id.get()
        has_user_key = False
        if user_id:
            try:
                from app.services.auth.user_api_key_store import get_user_api_key
                has_user_key = bool(
                    provider_name in TEXT_PROVIDER_NAMES
                    and get_user_api_key(str(user_id), provider_name)
                )
            except Exception as e:
                logger.error(f"Error checking user keys in get_specific_provider: {e}")

        if not provider_name or (provider_name not in self.providers and not has_user_key):
            return None

        if user_id and provider_name in USER_CONFIGURED_PROVIDER_NAMES and not has_user_key:
            logger.warning(
                "Model %s maps to %s, but user %s has not configured an API key",
                model_id,
                provider_name,
                user_id,
            )
            return None
            
        # Check status
        if provider_name in self.provider_statuses and not has_user_key:
            status = self.provider_statuses[provider_name]
            if status.quota_exceeded:
                raise QuotaExceededException(f"Provider {provider_name} for model {model_id} has exceeded quota")
            if not status.available:
                logger.warning(f"Requested provider {provider_name} is marked as unavailable: {status.unavailable_reason}")
                
        return provider_name

    async def generate_completion(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        user_id: Optional[str] = None,
        **kwargs
    ) -> tuple[str, str, str]:
        """
        Generate completion using available providers with automatic fallback.
        
        Args:
            messages: List of message dicts (role, content)
            model: Specific model ID to use (optional). If set, strict mode is enabled.
            **kwargs: Additional args passed to provider (temperature, max_tokens, etc.)
            
        Returns:
            Tuple of (generated_text, provider_name, model_name)
        """
        model = normalize_requested_model(model)
        auto_deadline = time.monotonic() + AUTO_PROVIDER_DEADLINE_SECONDS if model is None else None
        # Check provider health periodically
        if auto_deadline is None:
            await self._periodic_health_check()
        else:
            try:
                with anyio.fail_after(max(0, auto_deadline - time.monotonic())):
                    await self._periodic_health_check()
            except TimeoutError as exc:
                raise ProviderException("Auto provider deadline exceeded before output") from exc
        
        available_providers = []
        strict_mode = False
        
        # 1. STRICT MODE: If model is specified, try ONLY that provider
        if model:
            try:
                specific_provider_name = self.get_specific_provider(model, user_id=user_id)
                if specific_provider_name:
                    logger.info(f"Strict mode enabled: Using {specific_provider_name} for model {model}")
                    available_providers = [specific_provider_name]
                    strict_mode = True
                else:
                    logger.warning(f"Requested model {model} is not available for this user")
                    raise ProviderException(
                        f"Model {model} is not available. Configure the required API key or choose Auto."
                    )
            except QuotaExceededException as e:
                logger.warning(f"Strict mode quota exceeded for {model}: {e}")
                raise e

        # 2. AUTO MODE: Get all available if not in strict mode or strict failed (if we decide to fallback)
        if not available_providers:
            available_providers = self._get_available_providers(user_id=user_id)
        
        if not available_providers:
            logger.warning("No available providers for completion generation")
            raise ProviderException("No available AI providers")
        
        last_error = None
        
        for provider_name in available_providers:
            if auto_deadline is not None and time.monotonic() >= auto_deadline:
                last_error = "Auto provider deadline exceeded before output"
                break
            provider = None
            is_temp = False
            target_model = model
            try:
                provider, is_temp = self._get_provider_for_request(provider_name, user_id=user_id)
                if not provider:
                    continue
                # CloudCode owns a quality-ranked model/account pool. Passing a
                # concrete default here would accidentally disable its Auto rotation.
                target_model = model if strict_mode else (
                    None if provider_name == ProviderName.CLOUDCODE else provider.model
                )
                if provider_name == ProviderName.CLOUDFLARE:
                    if auto_deadline is None:
                        target_model = await _select_cloudflare_model(model, user_id or current_user_id.get(), messages)
                    else:
                        with anyio.fail_after(max(0, auto_deadline - time.monotonic())):
                            target_model = await _select_cloudflare_model(model, user_id or current_user_id.get(), messages)
                
                logger.debug(f"Attempting completion with {provider_name} (model: {target_model})")

                # Providers such as CloudCode choose the concrete model inside
                # the request. Clear any model left by an earlier call so their
                # reported runtime selection can be captured without staleness.
                current_model_used.set(None)
                reset_generation_usage()
                if auto_deadline is None:
                    response = await provider.chat_completion(messages, model=target_model, **kwargs)
                else:
                    with anyio.fail_after(max(0, auto_deadline - time.monotonic())):
                        response = await provider.chat_completion(messages, model=target_model, **kwargs)
                
                if not response:
                    raise ProviderException("Empty response from provider")
                
                # Success - cache this provider if not strict
                if not strict_mode:
                    self.cached_provider = provider_name
                current_provider_used.set(str(provider_name))
                resolved_model = (
                    current_model_used.get()
                    or target_model
                    or getattr(provider, "model", None)
                    or "auto"
                )
                current_model_used.set(resolved_model)
                await _record_observed_model_result(
                    provider_name, target_model or resolved_model, user_id or current_user_id.get()
                )
                    
                return response, provider_name, resolved_model
                
            except QuotaExceededException as e:
                await _record_observed_model_result(provider_name, target_model, user_id or current_user_id.get(), e)
                logger.warning(f"Provider {provider_name} quota exceeded: {e}")
                # A strict request can exhaust one model/account pool while
                # other CloudCode models remain usable. Do not poison the
                # provider-wide health state for a model-scoped quota error.
                if not is_temp and not strict_mode and provider_name != ProviderName.CLOUDCODE:
                    self._mark_provider_quota_exceeded(provider_name, str(e))
                last_error = str(e)
                if strict_mode:
                    raise e
                continue

            except Exception as e:
                await _record_observed_model_result(provider_name, target_model, user_id or current_user_id.get(), e)
                logger.warning(f"Provider {provider_name} failed: {e}")
                if not is_temp and not strict_mode and provider_name != ProviderName.CLOUDCODE:
                    self._mark_provider_error(provider_name, str(e))
                last_error = "Auto provider deadline exceeded before output" if isinstance(e, TimeoutError) else str(e)
                if strict_mode:
                    raise e
                if auto_deadline is not None and time.monotonic() >= auto_deadline:
                    break
                continue
            finally:
                if is_temp and provider:
                    await provider.close()
        
        logger.error(f"All providers failed for completion. Last error: {last_error}")
        raise ProviderException(f"All providers failed: {last_error}")

    async def stream_chat_completion(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        user_id: Optional[str] = None,
        **kwargs
    ) -> AsyncGenerator[str, None]:
        """
        Stream completion using available providers with automatic fallback.
        
        Args:
            messages: List of message dicts (role, content)
            model: Specific model ID to use (optional). If set, strict mode is enabled.
            **kwargs: Additional args passed to provider
            
        Yields:
            Generated text chunks
        """
        model = normalize_requested_model(model)
        auto_deadline = time.monotonic() + AUTO_PROVIDER_DEADLINE_SECONDS if model is None else None
        # Check provider health periodically
        if auto_deadline is None:
            await self._periodic_health_check()
        else:
            try:
                with anyio.fail_after(max(0, auto_deadline - time.monotonic())):
                    await self._periodic_health_check()
            except TimeoutError as exc:
                raise ProviderException("Auto provider deadline exceeded before output") from exc
        
        available_providers = []
        strict_mode = False
        
        # 1. STRICT MODE
        if model:
            try:
                specific_provider_name = self.get_specific_provider(model, user_id=user_id)
                if specific_provider_name:
                    logger.info(f"Strict mode enabled: Using {specific_provider_name} for streaming model {model}")
                    available_providers = [specific_provider_name]
                    strict_mode = True
                else:
                    logger.warning(f"Requested streaming model {model} is not available for this user")
                    raise ProviderException(
                        f"Model {model} is not available. Configure the required API key or choose Auto."
                    )
            except QuotaExceededException as e:
                logger.warning(f"Strict mode quota exceeded for {model}: {e}")
                raise e

        # 2. AUTO MODE
        if not available_providers:
            available_providers = self._get_available_providers(user_id=user_id)
        
        if not available_providers:
            logger.warning("No available providers for streaming")
            raise ProviderException("No available AI providers")
        
        last_error = None
        
        for provider_name in available_providers:
            if auto_deadline is not None and time.monotonic() >= auto_deadline:
                last_error = "Auto provider deadline exceeded before output"
                break
            provider = None
            is_temp = False
            stream_started = False
            target_model = model
            try:
                provider, is_temp = self._get_provider_for_request(provider_name, user_id=user_id)
                if not provider:
                    continue
                target_model = model if strict_mode else (
                    None if provider_name == ProviderName.CLOUDCODE else provider.model
                )
                if provider_name == ProviderName.CLOUDFLARE:
                    if auto_deadline is None:
                        target_model = await _select_cloudflare_model(model, user_id or current_user_id.get(), messages)
                    else:
                        with anyio.fail_after(max(0, auto_deadline - time.monotonic())):
                            target_model = await _select_cloudflare_model(model, user_id or current_user_id.get(), messages)
                current_provider_used.set(str(provider_name))
                current_model_used.set(target_model or getattr(provider, "model", None) or "auto")
                
                logger.debug(f"Attempting stream with {provider_name} (model: {target_model})")
                
                try:
                    stream = provider.stream_chat_completion(messages, model=target_model, **kwargs)
                    try:
                        while True:
                            try:
                                if stream_started or auto_deadline is None:
                                    chunk = await anext(stream)
                                else:
                                    with anyio.fail_after(max(0, auto_deadline - time.monotonic())):
                                        chunk = await anext(stream)
                            except StopAsyncIteration:
                                break
                            if chunk:
                                stream_started = True
                                yield chunk
                    finally:
                        if hasattr(stream, "aclose"):
                            await stream.aclose()
                finally:
                    if is_temp and provider:
                        await provider.close()
                
                if stream_started:
                    await _record_observed_model_result(
                        provider_name, target_model or current_model_used.get(), user_id or current_user_id.get()
                    )
                    # Success - cache this provider if not strict
                    if not strict_mode:
                        self.cached_provider = provider_name
                    return
                last_error = f"{provider_name} returned an empty stream"
                
            except QuotaExceededException as e:
                await _record_observed_model_result(provider_name, target_model, user_id or current_user_id.get(), e)
                logger.warning(f"Provider {provider_name} quota exceeded: {e}")
                if not is_temp and not strict_mode and provider_name != ProviderName.CLOUDCODE:
                    self._mark_provider_quota_exceeded(provider_name, str(e))
                last_error = "Auto provider deadline exceeded before output" if isinstance(e, TimeoutError) else str(e)
                if stream_started:
                    raise ProviderException(
                        "Provider stream was interrupted after output started; retry the request"
                    ) from e
                if strict_mode:
                    raise e
                if auto_deadline is not None and time.monotonic() >= auto_deadline:
                    break
                continue

            except Exception as e:
                await _record_observed_model_result(provider_name, target_model, user_id or current_user_id.get(), e)
                logger.warning(f"Provider {provider_name} failed: {e}")
                if not is_temp and not strict_mode and provider_name != ProviderName.CLOUDCODE:
                    self._mark_provider_error(provider_name, str(e))
                last_error = "Auto provider deadline exceeded before output" if isinstance(e, TimeoutError) else str(e)
                if stream_started:
                    raise ProviderException(
                        "Provider stream was interrupted after output started; retry the request"
                    ) from e
                if strict_mode:
                    raise e
                if auto_deadline is not None and time.monotonic() >= auto_deadline:
                    break
                continue
        
        logger.error(f"All providers failed for streaming. Last error: {last_error}")
        raise ProviderException(f"All providers failed: {last_error}")
    
    def _create_enhancement_prompt(self, text: str, document_type: str, target_language: str = "auto") -> str:
        """
        Create enhancement prompt based on document type and target language
        
        Args:
            text: Original OCR text
            document_type: Type of document
            target_language: Target language (auto, vi, en, etc.)
            
        Returns:
            Enhancement prompt
        """
        # Language-specific instructions
        language_instruction = ""
        if target_language == "vi":
            language_instruction = """
5. CRITICAL: If the text is in Vietnamese, you MUST add proper tone marks (dấu thanh):
   - à, á, ả, ã, ạ for 'a'
   - è, é, ẻ, ẽ, ẹ for 'e'
   - ì, í, ỉ, ĩ, ị for 'i'
   - ò, ó, ỏ, õ, ọ for 'o'
   - ù, ú, ủ, ũ, ụ for 'u'
   - ỳ, ý, ỷ, ỹ, ỵ for 'y'
   - đ for 'd'
   - And all compound vowels: ă, â, ê, ô, ơ, ư with their tones
6. If the text is in another language, translate it to Vietnamese with proper tone marks
7. Examples:
   - "Truong Dai hoc" → "Trường Đại học"
   - "Ha Noi" → "Hà Nội"
   - "Viet Nam" → "Việt Nam"
"""
        elif target_language == "en":
            language_instruction = "\n5. Translate to English if the text is in another language"
        
        base_prompt = f"""Please improve the following OCR text by:
1. Correcting spelling and OCR errors
2. Fixing formatting and spacing issues
3. Preserving the original structure and meaning
4. Maintaining all important information{language_instruction}
5. Keep markdown formatting when possible

IMPORTANT: Return ONLY the corrected text, without any explanations or comments.

Original OCR text:
"""
        
        if document_type == "code":
            base_prompt += "\nThis appears to be code or technical documentation. Please preserve code syntax and technical terms.\n"
        elif document_type == "invoice":
            base_prompt += "\nThis appears to be an invoice or receipt. Please preserve numbers, dates, and financial information accurately.\n"
        elif document_type == "form":
            base_prompt += "\nThis appears to be a form. Please preserve field labels and structure.\n"
        
        return base_prompt + f"\n{text}\n\nCorrected text:"
    
    def _create_vision_prompt(self, target_language: str = "auto") -> str:
        """
        Create vision prompt for image-based OCR
        
        Args:
            target_language: Target language
            
        Returns:
            Vision prompt
        """
        base_prompt = "Please extract and correct the text from this image, fixing any OCR errors."
        
        if target_language == "vi":
            base_prompt += """ 
CRITICAL: Ensure Vietnamese text has proper tone marks (dấu thanh):
- Use à, á, ả, ã, ạ, ă, ằ, ắ, ẳ, ẵ, ặ, â, ầ, ấ, ẩ, ẫ, ậ for 'a'
- Use è, é, ẻ, ẽ, ẹ, ê, ề, ế, ể, ễ, ệ for 'e'
- Use ò, ó, ỏ, õ, ọ, ô, ồ, ố, ổ, ỗ, ộ, ơ, ờ, ớ, ở, ỡ, ợ for 'o'
- Use ù, ú, ủ, ũ, ụ, ư, ừ, ứ, ử, ữ, ự for 'u'
- Use đ for 'd'

If text is in another language, translate to Vietnamese with proper tone marks.
Return ONLY the corrected text."""
        elif target_language == "en":
            base_prompt += " If text is in another language, translate to English. Return ONLY the corrected text."
        else:
            base_prompt += " Return ONLY the corrected text."
        
        return base_prompt
    
    def _detect_improvements(self, original: str, enhanced: str) -> List[str]:
        """
        Detect what improvements were made
        
        Args:
            original: Original text
            enhanced: Enhanced text
            
        Returns:
            List of improvement descriptions
        """
        improvements = []
        
        # Simple heuristics for detecting improvements
        if len(enhanced) > len(original) * 1.1:
            improvements.append("Added missing content")
        elif len(enhanced) < len(original) * 0.9:
            improvements.append("Removed redundant content")
        
        if original.count('\n') != enhanced.count('\n'):
            improvements.append("Improved formatting")
        
        if original.lower() != enhanced.lower():
            improvements.append("Corrected spelling/grammar")
        
        return improvements
    
    def _get_available_providers(self, user_id: Optional[str] = None) -> List[str]:
        """
        Get list of available providers in priority order.
        Takes into account both system default providers and user-configured providers.
        """
        if not user_id:
            user_id = current_user_id.get()
            
        available = []
        user_configured = set()
        if user_id:
            try:
                from app.services.auth.user_api_key_store import get_user_api_key
                for provider_name in TEXT_PROVIDER_NAMES:
                    if get_user_api_key(str(user_id), provider_name):
                        user_configured.add(provider_name)
            except Exception as e:
                logger.error(f"Error reading user configured keys in _get_available_providers: {e}")
                
        seen = set()
        
        # 1. Iterate through config priority list first
        for config in self.provider_configs:
            provider_name = config.name
            if provider_name in seen:
                continue
                
            # If user has a custom key, it overrides the system key/status check
            if provider_name in user_configured:
                available.append(provider_name)
                seen.add(provider_name)
                continue

            if user_id and provider_name in USER_CONFIGURED_PROVIDER_NAMES:
                continue
                
            # Otherwise, check system availability status
            if provider_name in self.provider_statuses:
                status = self.provider_statuses[provider_name]
                if status.available and not status.quota_exceeded:
                    available.append(provider_name)
                    seen.add(provider_name)
                    
        # 2. Add any other providers user has custom keys for that weren't in self.provider_configs
        for provider_name in USER_PROVIDER_PRIORITY:
            if provider_name not in user_configured:
                continue
            if provider_name not in seen:
                available.append(provider_name)
                seen.add(provider_name)
                
        return available
    
    def _mark_provider_quota_exceeded(self, provider_name: str, error_msg: str):
        """Mark provider as quota exceeded"""
        if provider_name in self.provider_statuses:
            status = self.provider_statuses[provider_name]
            status.available = False
            status.quota_exceeded = True
            status.unavailable_reason = "quota_exceeded"
            status.error_message = error_msg
            status.last_check = datetime.now()
            # Set quota reset time (estimate 24 hours for most providers)
            status.quota_reset_time = datetime.now() + timedelta(hours=24)
            
            logger.warning(f"Provider {provider_name} marked as quota exceeded")
    
    def _mark_provider_rate_limited(self, provider_name: str, error_msg: str):
        """Mark provider as rate limited"""
        if provider_name in self.provider_statuses:
            status = self.provider_statuses[provider_name]
            status.available = False
            status.unavailable_reason = "rate_limit"
            status.error_message = error_msg
            status.last_check = datetime.now()
            # Set shorter cooldown for rate limits (2 minutes)
            status.quota_reset_time = datetime.now() + timedelta(minutes=2)
            
            logger.warning(f"Provider {provider_name} marked as rate limited for 2 minutes")
    
    def _mark_provider_error(self, provider_name: str, error_msg: str):
        """Mark provider as having an error"""
        if provider_name in self.provider_statuses:
            status = self.provider_statuses[provider_name]
            
            # Check if this error is likely request-specific or temporary
            error_lower = error_msg.lower()
            if provider_name == ProviderName.CLOUDCODE and any(
                marker in error_lower
                for marker in (
                    "model_unavailable",
                    "model unavailable",
                    "model not found",
                    "retired the selected model",
                    "unsupported model",
                )
            ):
                # CloudCode can route the next Auto request to another model.
                # Retiring one model must not put the whole provider on cooldown.
                status.error_message = error_msg
                status.last_check = datetime.now()
                return
            temporary_keywords = ["rate", "limit", "tpm", "rpm", "too large", "context", "overloaded", "timeout", "exhausted", "429"]
            is_temporary = any(kw in error_lower for kw in temporary_keywords)
            
            if is_temporary:
                logger.warning(f"Provider {provider_name} encountered request-specific/temporary error: {error_msg}. NOT marking as unavailable.")
                status.error_message = error_msg
                status.last_check = datetime.now()
                return

            status.available = False
            status.unavailable_reason = "api_error"
            status.error_message = error_msg
            status.last_check = datetime.now()
            # Set a 5-minute cooldown/retry time for API errors
            status.quota_reset_time = datetime.now() + timedelta(minutes=5)
            
            logger.error(f"Provider {provider_name} marked as error (retry in 5 minutes): {error_msg}")
    
    async def _periodic_health_check(self):
        """Perform periodic health checks on providers"""
        now = datetime.now()
        
        # Check every 5 minutes
        if now - self.last_health_check < timedelta(minutes=5):
            return
        
        logger.debug("Performing periodic provider health check")
        
        for provider_name, provider in self.providers.items():
            try:
                # Check if provider should be retried (cooldown/quota reset time passed)
                status = self.provider_statuses.get(provider_name)
                if status and not status.available and status.quota_reset_time:
                    if now >= status.quota_reset_time:
                        logger.info(f"Retrying provider {provider_name} after cooldown")
                        status.available = True
                        status.quota_exceeded = False
                        status.unavailable_reason = None
                        status.quota_reset_time = None
                
                # Perform health check
                if status:
                    # Run health check if available OR if unavailable due to error/health_check_failed
                    should_check = status.available or (status.unavailable_reason in ["health_check_failed", "api_error"])
                    if should_check:
                        start_time = time.time()
                        is_healthy = await provider.check_health()
                        response_time = int((time.time() - start_time) * 1000)
                        
                        status.last_check = now
                        status.response_time_ms = response_time
                        
                        if not is_healthy and status.available:
                            logger.warning(f"Provider {provider_name} failed health check")
                            status.available = False
                            status.unavailable_reason = "health_check_failed"
                            status.quota_reset_time = now + timedelta(minutes=5)
                        elif is_healthy and not status.available:
                            logger.info(f"Provider {provider_name} recovered")
                            status.available = True
                            status.quota_exceeded = False
                            status.unavailable_reason = None
                            status.error_message = None
                            status.quota_reset_time = None
                            
            except Exception as e:
                logger.error(f"Health check failed for {provider_name}: {e}")
        
        self.last_health_check = now
    
    async def get_provider_status(self) -> Dict[str, ProviderStatus]:
        """
        Get health status of all providers
        
        Returns:
            Dict mapping provider name to status
        """
        await self._periodic_health_check()
        return self.provider_statuses.copy()
    
    def get_active_provider(self) -> Optional[str]:
        """
        Get currently active/cached provider name
        
        Returns:
            Active provider name or None
        """
        return self.cached_provider
    
    async def close(self):
        """Close all provider connections"""
        for provider in self.providers.values():
            if hasattr(provider, 'close'):
                await provider.close()
        logger.info("Closed all provider connections")


# Global provider manager instance
manager = AIProviderManager()

# Alias for backward compatibility
provider_manager = manager


def get_ai_provider_manager() -> AIProviderManager:
    """Return the process-wide manager; request credentials remain ContextVar-scoped."""
    return manager
