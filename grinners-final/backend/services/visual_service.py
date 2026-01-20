"""
============================================
GRINNERS AI - Visual Service
============================================
Image generation using Google Imagen API
"""

import os
import logging
from typing import Dict, Optional
import base64
import io

logger = logging.getLogger("grinners-ai.visual")

# Try to import Vertex AI
try:
    from google.cloud import aiplatform
    from vertexai.preview.vision_models import ImageGenerationModel
    VERTEX_AVAILABLE = True
except ImportError:
    VERTEX_AVAILABLE = False
    logger.warning("Vertex AI not available - visual generation will use placeholders")

# Configuration
GCP_PROJECT = os.getenv("GCP_PROJECT")
GCP_LOCATION = os.getenv("GCP_LOCATION", "europe-west1")


class VisualService:
    """Service for generating marketing visuals"""
    
    def __init__(self):
        self.model = None
        
        if VERTEX_AVAILABLE and GCP_PROJECT:
            try:
                aiplatform.init(project=GCP_PROJECT, location=GCP_LOCATION)
                self.model = ImageGenerationModel.from_pretrained("imagen-3.0-generate-001")
                logger.info("Imagen model initialized")
            except Exception as e:
                logger.warning(f"Could not initialize Imagen: {str(e)}")
    
    async def generate(
        self,
        visual_type: str,
        prompt: str,
        style: str = "modern",
        aspect_ratio: str = "1:1"
    ) -> Dict:
        """Generate visual content"""
        
        # Build enhanced prompt based on visual type
        enhanced_prompt = self._build_prompt(visual_type, prompt, style)
        
        # Get dimensions from aspect ratio
        width, height = self._get_dimensions(aspect_ratio)
        
        if self.model:
            try:
                # Generate with Imagen
                images = self.model.generate_images(
                    prompt=enhanced_prompt,
                    number_of_images=1,
                    aspect_ratio=aspect_ratio,
                    safety_filter_level="block_some",
                    person_generation="allow_adult",
                )
                
                if images and len(images) > 0:
                    # Get the first image
                    image = images[0]
                    
                    # Save to cloud storage (in production)
                    # For now, return base64
                    image_bytes = image._image_bytes
                    image_base64 = base64.b64encode(image_bytes).decode('utf-8')
                    
                    return {
                        "image_url": f"data:image/png;base64,{image_base64}",
                        "thumbnail_url": f"data:image/png;base64,{image_base64}",
                        "model": "imagen-3.0",
                        "prompt_used": enhanced_prompt
                    }
                    
            except Exception as e:
                logger.error(f"Imagen generation failed: {str(e)}")
        
        # Fallback to placeholder
        return self._get_placeholder(visual_type, width, height)
    
    def _build_prompt(self, visual_type: str, prompt: str, style: str) -> str:
        """Build enhanced prompt based on visual type"""
        
        style_modifiers = {
            "modern": "clean, minimalist, professional, modern design",
            "minimalist": "ultra-minimal, white space, simple, elegant",
            "vibrant": "colorful, energetic, bold colors, dynamic",
            "professional": "corporate, business, trustworthy, clean",
            "playful": "fun, friendly, casual, approachable",
            "elegant": "luxurious, sophisticated, premium, refined"
        }
        
        type_templates = {
            "social_graphic": f"""Create a social media post graphic: {prompt}
Style: {style_modifiers.get(style, style)}
Requirements: Eye-catching, clear text area, shareable, engaging visuals
Do not include any text in the image.""",
            
            "infographic": f"""Create an infographic visualization: {prompt}
Style: {style_modifiers.get(style, style)}
Requirements: Data visualization, clear hierarchy, professional charts
Do not include any text - leave space for text overlay.""",
            
            "ad_creative": f"""Create an advertising banner: {prompt}
Style: {style_modifiers.get(style, style)}
Requirements: Attention-grabbing, clear focal point, space for CTA button
Do not include any text in the image.""",
            
            "thumbnail": f"""Create a video thumbnail: {prompt}
Style: {style_modifiers.get(style, style)}
Requirements: High contrast, expressive, curiosity-inducing, clear subject
Do not include any text in the image."""
        }
        
        return type_templates.get(visual_type, f"{prompt}. Style: {style_modifiers.get(style, style)}")
    
    def _get_dimensions(self, aspect_ratio: str) -> tuple:
        """Get pixel dimensions from aspect ratio"""
        dimensions = {
            "1:1": (1024, 1024),
            "16:9": (1792, 1008),
            "9:16": (1008, 1792),
            "4:5": (896, 1120),
            "3:4": (896, 1194),
            "4:3": (1194, 896)
        }
        return dimensions.get(aspect_ratio, (1024, 1024))
    
    def _get_placeholder(self, visual_type: str, width: int, height: int) -> Dict:
        """Return placeholder image URL"""
        
        # Use a placeholder service
        colors = {
            "social_graphic": "6366f1",  # Indigo
            "infographic": "8b5cf6",  # Purple
            "ad_creative": "ec4899",  # Pink
            "thumbnail": "f59e0b"  # Amber
        }
        
        color = colors.get(visual_type, "6366f1")
        
        placeholder_url = f"https://via.placeholder.com/{width}x{height}/{color}/ffffff?text={visual_type.replace('_', '+')}"
        
        return {
            "image_url": placeholder_url,
            "thumbnail_url": placeholder_url,
            "model": "placeholder",
            "note": "Imagen API not configured - using placeholder"
        }


class ImageEditService:
    """Service for editing/enhancing images"""
    
    def __init__(self):
        self.model = None
        # Would initialize image editing model here
    
    async def remove_background(self, image_url: str) -> Dict:
        """Remove background from image"""
        # Implementation would use a background removal service
        return {"error": "Not implemented"}
    
    async def resize(self, image_url: str, width: int, height: int) -> Dict:
        """Resize image"""
        # Implementation would use PIL or similar
        return {"error": "Not implemented"}
    
    async def add_text_overlay(
        self,
        image_url: str,
        text: str,
        position: str = "center",
        font_size: int = 32
    ) -> Dict:
        """Add text overlay to image"""
        # Implementation would use PIL
        return {"error": "Not implemented"}


# Visual Templates for different platforms
VISUAL_TEMPLATES = {
    "instagram_post": {
        "aspect_ratio": "1:1",
        "dimensions": (1080, 1080),
        "safe_zone": {"top": 120, "bottom": 120, "left": 40, "right": 40}
    },
    "instagram_story": {
        "aspect_ratio": "9:16",
        "dimensions": (1080, 1920),
        "safe_zone": {"top": 200, "bottom": 200, "left": 40, "right": 40}
    },
    "facebook_post": {
        "aspect_ratio": "16:9",
        "dimensions": (1200, 675),
        "safe_zone": {"top": 60, "bottom": 60, "left": 40, "right": 40}
    },
    "twitter_post": {
        "aspect_ratio": "16:9",
        "dimensions": (1200, 675),
        "safe_zone": {"top": 60, "bottom": 60, "left": 40, "right": 40}
    },
    "linkedin_post": {
        "aspect_ratio": "1:1",
        "dimensions": (1200, 1200),
        "safe_zone": {"top": 100, "bottom": 100, "left": 60, "right": 60}
    },
    "youtube_thumbnail": {
        "aspect_ratio": "16:9",
        "dimensions": (1280, 720),
        "safe_zone": {"top": 40, "bottom": 100, "left": 40, "right": 200}
    },
    "google_display_ad": {
        "aspect_ratio": "16:9",
        "dimensions": (1200, 628),
        "safe_zone": {"top": 40, "bottom": 40, "left": 40, "right": 40}
    }
}


def get_template_for_platform(platform: str) -> Dict:
    """Get visual template for a specific platform"""
    return VISUAL_TEMPLATES.get(platform, VISUAL_TEMPLATES["instagram_post"])
