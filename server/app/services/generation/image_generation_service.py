"""Image generation across configured providers; availability and billing vary."""
import base64
import io
import os
import logging
import time
import urllib.parse
from dataclasses import dataclass
from typing import Optional, List

import httpx

from app.core.config import settings
from app.services.auth.api_key_service import get_key_manager

logger = logging.getLogger(__name__)


@dataclass
class ImageGenerationResult:
    """Kết quả từ việc tạo ảnh."""
    success: bool
    images: List[str]  # Ảnh được mã hóa Base64
    prompt: str
    model: str
    provider: str
    error: Optional[str] = None
    processing_time_ms: int = 0


class ImageGenerationService:
    """
    Provider order is defined in generate(). Each provider may require
    credentials, available quota and payment; callers can pin an exact model.
    """
    
    # Các điểm cuối API
    
    # Cài đặt mặc định
    DEFAULT_ASPECT_RATIO = "1:1"
    DEFAULT_NUM_IMAGES = 1
    ASPECT_RATIOS = ["1:1", "3:4", "4:3", "9:16", "16:9"]
    
    def __init__(self):
        self.key_manager = get_key_manager()
        # Build API URLs dynamically from settings to allow .env configuration
        self.STABILITY_API_URL = f"https://api.stability.ai/v1/generation/{settings.STABILITY_IMAGE_MODEL}/text-to-image"
    
    def _get_dimensions(self, aspect_ratio: str) -> tuple:
        """Chuyển đổi tỷ lệ khung hình sang chiều rộng/chiều cao."""
        dimensions = {
            "1:1": (1024, 1024),
            "3:4": (768, 1024),
            "4:3": (1024, 768),
            "9:16": (576, 1024),
            "16:9": (1024, 576),
        }
        return dimensions.get(aspect_ratio, (1024, 1024))
    
    async def generate(
        self,
        prompt: str,
        num_images: int = 1,
        aspect_ratio: str = "1:1",
        negative_prompt: Optional[str] = None,
        preferred_provider: Optional[str] = None,
        model: Optional[str] = None,
        provider_only: bool = False,
    ) -> ImageGenerationResult:
        """
        Tạo ảnh từ mô tả văn bản sử dụng nhà cung cấp tốt nhất có sẵn.
        
        Args:
            prompt: Mô tả văn bản của ảnh
            num_images: Số lượng ảnh (1-4)
            aspect_ratio: Tỷ lệ khung hình (1:1, 3:4, 4:3, 9:16, 16:9)
            negative_prompt: Những gì cần tránh
            preferred_provider: Chỉ định nhà cung cấp cụ thể (tùy chọn)
            model: Tên mô hình ảnh cụ thể được yêu cầu (tùy chọn)
            
        Returns:
            ImageGenerationResult với ảnh được mã hóa base64
        """
        start_time = time.time()
        num_images = max(1, min(4, num_images))
        if aspect_ratio not in self.ASPECT_RATIOS:
            aspect_ratio = self.DEFAULT_ASPECT_RATIO
        
        width, height = self._get_dimensions(aspect_ratio)
        errors = []
        
        # Danh sách các nhà cung cấp/mô hình theo thứ tự fallback tối ưu do người dùng yêu cầu:
        # 1. Gemini 3.1 Flash Image (current Cloud Code image quota)
        # 2. Gemini 3 Pro Image (legacy Cloud Code fallback)
        # 3. FLUX (pollinations: flux)
        # 4. Stable Diffusion XL (huggingface: sdxl)
        # 5. SDXL (stability: stable-diffusion-xl)
        providers = [
            ("cloudcode", "cloudcode_gemini31", lambda **kw: self._generate_with_cloudcode(model="gemini-3.1-flash-image", **kw), "gemini-3.1-flash-image"),
            ("cloudcode", "cloudcode_gemini3", lambda **kw: self._generate_with_cloudcode(model="gemini-3-pro-image", **kw), "gemini-3-pro-image"),
            ("pollinations", "pollinations", self._generate_with_pollinations, "flux"),
            ("huggingface", "huggingface", self._generate_with_huggingface, "sdxl"),
            ("stability", "stability", self._generate_with_stability, "stable-diffusion-xl"),
        ]
        
        # Nếu yêu cầu mô hình hoặc nhà cung cấp cụ thể, đưa nó lên đầu danh sách thử
        target = model or preferred_provider
        if target in ("together", "flux-schnell", "stable-diffusion", "gemini-2.0-flash-img", "imagen-3") or preferred_provider == "together":
            return ImageGenerationResult(
                success=False, images=[], prompt=prompt, model=str(target),
                provider="none", error="Requested image provider is no longer supported",
            )
        if target == "auto-image":
            from app.services.infrastructure.ai_providers.cloudcode_provider_service import get_cloudcode_manager

            cloudcode = get_cloudcode_manager()
            providers = [
                item for item in providers
                if (
                    any(
                        account.is_available and account.has_quota_for_model(item[3])
                        for account in cloudcode._accounts_for_request()
                    ) if item[0] == "cloudcode" else (
                        bool(os.getenv("POLLINATIONS_API_KEY", "").strip())
                        if item[0] == "pollinations"
                        else bool(self.key_manager.get_key(item[0]))
                    )
                )
            ]
            if not providers:
                return ImageGenerationResult(
                    success=False, images=[], prompt=prompt, model="auto-image",
                    provider="none", error="No configured image model has available quota",
                )
        if target and target not in ("auto", "auto-image"):
            providers = sorted(providers, key=lambda x: 0 if (x[3] == target or x[0] == target or x[1] == target) else 1)
            if provider_only:
                providers = [
                    item for item in providers
                    if item[3] == target or item[0] == target or item[1] == target
                ]
                if not providers:
                    return ImageGenerationResult(
                        success=False, images=[], prompt=prompt, model=str(target),
                        provider=str(target), error="Requested image provider is unavailable",
                        processing_time_ms=int((time.time() - start_time) * 1000),
                    )
        
        for provider_name, label, provider_func, model_id in providers:
            logger.info(f"Trying {label} ({provider_name}) for image generation...")
            
            try:
                result = await provider_func(
                    prompt=prompt,
                    width=width,
                    height=height,
                    negative_prompt=negative_prompt,
                )
                
                if result.success:
                    result.processing_time_ms = int((time.time() - start_time) * 1000)
                    logger.info(f"✅ {label} succeeded in {result.processing_time_ms}ms")
                    return result
                else:
                    errors.append(f"{label}: {result.error}")
                    logger.info(f"❌ {label} failed: {result.error}")
            except Exception as e:
                errors.append(f"{label}: {str(e)}")
                logger.warning(f"❌ {label} exception: {e}")
        
        # Tất cả nhà cung cấp đều thất bại
        return ImageGenerationResult(
            success=False,
            images=[],
            prompt=prompt,
            model="none",
            provider="none",
            error="Tất cả nhà cung cấp đều thất bại:\n" + "\n".join(errors),
            processing_time_ms=int((time.time() - start_time) * 1000),
        )
    
    # =========================================================================
    # Pollinations image API requires a server-side key.
    # =========================================================================
    async def _generate_with_pollinations(
        self,
        prompt: str,
        width: int,
        height: int,
        negative_prompt: Optional[str] = None,
    ) -> ImageGenerationResult:
        """
        Pollinations.ai image generation through the authenticated API.
        """
        api_key = os.getenv("POLLINATIONS_API_KEY", "").strip()
        if not api_key:
            return ImageGenerationResult(
                success=False, images=[], prompt=prompt, model="flux", provider="pollinations",
                error="POLLINATIONS_API_KEY is required",
            )
        try:
            encoded_prompt = urllib.parse.quote(prompt, safe="")
            # Các mô hình có sẵn: flux, flux-realism, flux-anime, flux-3d, turbo, any-dark
            model = "flux"
            
            url = f"https://gen.pollinations.ai/image/{encoded_prompt}"
            params = {"width": width, "height": height, "model": model, "nologo": "true"}
            
            if negative_prompt:
                params["negative"] = negative_prompt
            
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    url, params=params, headers={"Authorization": f"Bearer {api_key}"},
                    timeout=120.0, follow_redirects=True,
                )
                
                if response.status_code == 200:
                    content_type = response.headers.get("content-type", "")
                    if "image" in content_type:
                        image_base64 = base64.b64encode(response.content).decode("utf-8")
                        return ImageGenerationResult(
                            success=True, images=[image_base64], prompt=prompt,
                            model="FLUX", provider="pollinations",
                        )
                
                return ImageGenerationResult(
                    success=False, images=[], prompt=prompt,
                    model="FLUX", provider="pollinations",
                    error=f"HTTP {response.status_code}",
                )
                
        except Exception as e:
            return ImageGenerationResult(
                success=False, images=[], prompt=prompt,
                model="FLUX", provider="pollinations",
                error=str(e),
            )
    
    # =========================================================================
    # NHÀ CUNG CẤP 3: Hugging Face (SDXL) - GÓI MIỄN PHÍ
    # =========================================================================
    async def _generate_with_huggingface(
        self,
        prompt: str,
        width: int,
        height: int,
        negative_prompt: Optional[str] = None,
    ) -> ImageGenerationResult:
        """
        Hugging Face Inference API - Stable Diffusion XL.
        Có gói MIỄN PHÍ. Lấy token: https://huggingface.co/settings/tokens
        """
        api_key = self.key_manager.get_key("huggingface")
        
        if not api_key:
            return ImageGenerationResult(
                success=False, images=[], prompt=prompt,
                model="SDXL", provider="huggingface",
                error="No Hugging Face token. Get free at https://huggingface.co/settings/tokens",
            )
        
        try:
            from huggingface_hub import AsyncInferenceClient

            async with AsyncInferenceClient(
                provider=settings.HUGGINGFACE_IMAGE_PROVIDER, token=api_key, timeout=120.0,
            ) as client:
                image = await client.text_to_image(
                    prompt, model=settings.HUGGINGFACE_IMAGE_MODEL,
                    width=width, height=height, negative_prompt=negative_prompt,
                )
            buffer = io.BytesIO()
            image.save(buffer, format="PNG")
            self.key_manager.mark_success("huggingface", api_key)
            return ImageGenerationResult(
                success=True, images=[base64.b64encode(buffer.getvalue()).decode("ascii")],
                prompt=prompt, model=settings.HUGGINGFACE_IMAGE_MODEL, provider="huggingface",
            )

        except Exception as e:
            return ImageGenerationResult(
                success=False, images=[], prompt=prompt,
                model="SDXL", provider="huggingface",
                error=str(e),
            )
    
    # =========================================================================
    # NHÀ CUNG CẤP 4: Cloud Code (Imagen-3) - MIỄN PHÍ QUA TÀI KHOẢN
    # =========================================================================
    async def _generate_with_cloudcode(
        self,
        prompt: str,
        width: int,
        height: int,
        negative_prompt: Optional[str] = None,
        model: str = "gemini-3.1-flash-image",
    ) -> ImageGenerationResult:
        """Cloud Code API với mô hình Imagen-3 / Gemini-3-pro-image."""
        try:
            from app.services.infrastructure.ai_providers.cloudcode_provider_service import get_cloudcode_manager
            manager = get_cloudcode_manager()
            
            if not manager or not manager.list_accounts():
                return ImageGenerationResult(
                    success=False, images=[], prompt=prompt,
                    model=model, provider="cloudcode",
                    error="No Cloud Code accounts available",
                )
            
            # Thử tạo ảnh gốc với model chỉ định
            response = await manager.generate_image(prompt=prompt, num_images=1, model=model)
            
            if response and response.get("success") and response.get("images"):
                return ImageGenerationResult(
                    success=True,
                    images=response["images"],
                    prompt=prompt,
                    model=response.get("model", model),
                    provider="cloudcode",
                )
            
            return ImageGenerationResult(
                success=False, images=[], prompt=prompt,
                model=model, provider="cloudcode",
                error=response.get("error", "Image generation failed") if response else "No response",
            )
            
        except Exception as e:
            return ImageGenerationResult(
                success=False, images=[], prompt=prompt,
                model=model, provider="cloudcode",
                error=str(e),
            )
    
    # =========================================================================
    # NHÀ CUNG CẤP 5: Stability AI (Stable Diffusion) - GÓI MIỄN PHÍ
    # =========================================================================
    async def _generate_with_stability(
        self,
        prompt: str,
        width: int,
        height: int,
        negative_prompt: Optional[str] = None,
    ) -> ImageGenerationResult:
        """
        Stability AI - Stable Diffusion.
        Gói MIỄN PHÍ: 25 credits. Lấy key: https://platform.stability.ai/
        """
        api_key = self.key_manager.get_key("stability")
        
        if not api_key:
            return ImageGenerationResult(
                success=False, images=[], prompt=prompt,
                model="stable-diffusion", provider="stability",
                error="No Stability AI key. Get free at https://platform.stability.ai/",
            )
        
        try:
            # Stability yêu cầu kích thước cụ thể
            valid_dims = [(512, 512), (768, 768), (1024, 1024), (512, 768), (768, 512)]
            if (width, height) not in valid_dims:
                width, height = 1024, 1024
            
            payload = {
                "text_prompts": [{"text": prompt, "weight": 1}],
                "cfg_scale": 7,
                "height": height,
                "width": width,
                "samples": 1,
                "steps": 30,
            }
            
            if negative_prompt:
                payload["text_prompts"].append({"text": negative_prompt, "weight": -1})
            
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    self.STABILITY_API_URL,
                    headers={
                        "Authorization": f"Bearer {api_key}",
                        "Content-Type": "application/json",
                        "Accept": "application/json",
                    },
                    json=payload,
                    timeout=120.0,
                )
                
                if response.status_code == 200:
                    data = response.json()
                    images = [art["base64"] for art in data.get("artifacts", []) if "base64" in art]
                    
                    if images:
                        self.key_manager.mark_success("stability", api_key)
                        return ImageGenerationResult(
                            success=True, images=images, prompt=prompt,
                            model=settings.STABILITY_IMAGE_MODEL, provider="stability",
                        )
                
                error_msg = f"HTTP {response.status_code}"
                if response.status_code in [401, 402, 429]:
                    self.key_manager.mark_error("stability", api_key, error_msg, 300)
                
                return ImageGenerationResult(
                    success=False, images=[], prompt=prompt,
                    model="stable-diffusion-xl", provider="stability",
                    error=error_msg,
                )
                
        except Exception as e:
            return ImageGenerationResult(
                success=False, images=[], prompt=prompt,
                model="stable-diffusion-xl", provider="stability",
                error=str(e),
            )
    
# Instance singleton
_image_service: Optional[ImageGenerationService] = None


def get_image_generation_service() -> ImageGenerationService:
    """Lấy instance dịch vụ tạo ảnh."""
    global _image_service
    if _image_service is None:
        _image_service = ImageGenerationService()
    return _image_service
