"""
============================================
GRINNERS AI - Gemini Service
============================================
Integration with Google Gemini 3 Flash API
"""

import os
import json
import logging
from typing import Optional, Dict, Any, List
import google.generativeai as genai
from google.generativeai.types import HarmCategory, HarmBlockThreshold

logger = logging.getLogger("grinners-ai.gemini")

# Configuration
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash-preview-05-20")  # Using stable 2.5 Flash

# Configure Gemini
if GEMINI_API_KEY:
    genai.configure(api_key=GEMINI_API_KEY)

# Safety settings
SAFETY_SETTINGS = {
    HarmCategory.HARM_CATEGORY_HARASSMENT: HarmBlockThreshold.BLOCK_ONLY_HIGH,
    HarmCategory.HARM_CATEGORY_HATE_SPEECH: HarmBlockThreshold.BLOCK_ONLY_HIGH,
    HarmCategory.HARM_CATEGORY_SEXUALLY_EXPLICIT: HarmBlockThreshold.BLOCK_ONLY_HIGH,
    HarmCategory.HARM_CATEGORY_DANGEROUS_CONTENT: HarmBlockThreshold.BLOCK_ONLY_HIGH,
}


class GeminiService:
    """Service for interacting with Google Gemini API"""
    
    def __init__(self, model_name: str = None):
        self.model_name = model_name or GEMINI_MODEL
        self.model = None
        
        if GEMINI_API_KEY:
            self.model = genai.GenerativeModel(
                model_name=self.model_name,
                safety_settings=SAFETY_SETTINGS,
                generation_config={
                    "temperature": 0.7,
                    "top_p": 0.9,
                    "top_k": 40,
                    "max_output_tokens": 8192,
                }
            )
    
    async def generate(
        self,
        prompt: str,
        system_prompt: str = None,
        temperature: float = 0.7,
        max_tokens: int = 8192,
        response_format: str = "text"  # text or json
    ) -> Dict[str, Any]:
        """Generate content using Gemini"""
        
        if not self.model:
            return self._fallback_response(prompt)
        
        try:
            # Build the full prompt
            full_prompt = prompt
            if system_prompt:
                full_prompt = f"{system_prompt}\n\n{prompt}"
            
            # Add JSON instruction if needed
            if response_format == "json":
                full_prompt += "\n\nIMPORTANT: Respond ONLY with valid JSON, no markdown or explanation."
            
            # Generate response
            response = await self.model.generate_content_async(
                full_prompt,
                generation_config={
                    "temperature": temperature,
                    "max_output_tokens": max_tokens,
                }
            )
            
            content = response.text
            
            # Parse JSON if needed
            if response_format == "json":
                try:
                    # Clean up JSON
                    content = content.strip()
                    if content.startswith("```json"):
                        content = content[7:]
                    if content.startswith("```"):
                        content = content[3:]
                    if content.endswith("```"):
                        content = content[:-3]
                    content = json.loads(content.strip())
                except json.JSONDecodeError:
                    logger.warning("Failed to parse JSON response, returning raw text")
            
            return {
                "content": content,
                "model": self.model_name,
                "tokens": response.usage_metadata.total_token_count if hasattr(response, 'usage_metadata') else None
            }
            
        except Exception as e:
            logger.error(f"Gemini API error: {str(e)}")
            return self._fallback_response(prompt)
    
    async def analyze_business(
        self,
        domain: str,
        html_content: str,
        template: str = "general",
        language: str = "en"
    ) -> Dict[str, Any]:
        """Analyze business from website content"""
        
        system_prompt = f"""You are an expert marketing analyst. Analyze the following website and provide comprehensive business intelligence.
        
Business Template: {template}
Report Language: {language}

Analyze and provide JSON with these sections:
- business_profile: name, industry, target_audience, unique_value_proposition, company_size
- brand_archetype: primary archetype, voice guidelines, messaging dos/donts
- buyer_personas: list of 2-3 personas with name, role, goals, challenges, objections
- psychographics: core_values, hidden_fears, deep_desires, aspirations"""

        prompt = f"""Domain: {domain}

Website Content:
{html_content[:15000]}

Provide the business intelligence analysis in JSON format."""

        return await self.generate(
            prompt=prompt,
            system_prompt=system_prompt,
            temperature=0.3,
            response_format="json"
        )
    
    async def generate_swot(
        self,
        business_profile: Dict,
        seo_data: Dict,
        competitor_data: Dict = None,
        language: str = "en"
    ) -> Dict[str, Any]:
        """Generate SWOT analysis"""
        
        system_prompt = f"""You are a strategic business consultant. Generate a comprehensive SWOT analysis.
Report Language: {language}

Provide JSON with:
- strengths: list of 4-5 strengths
- weaknesses: list of 4-5 weaknesses
- opportunities: list of 4-5 opportunities
- threats: list of 4-5 threats
- strategic_recommendations: list of 3 key recommendations"""

        prompt = f"""Business Profile:
{json.dumps(business_profile, indent=2)}

SEO Data:
{json.dumps(seo_data, indent=2) if seo_data else 'Not available'}

Competitor Analysis:
{json.dumps(competitor_data, indent=2) if competitor_data else 'Not available'}

Generate SWOT analysis in JSON format."""

        return await self.generate(
            prompt=prompt,
            system_prompt=system_prompt,
            temperature=0.4,
            response_format="json"
        )
    
    async def generate_blue_ocean(
        self,
        business_profile: Dict,
        competitors: List[Dict],
        industry: str,
        language: str = "en"
    ) -> Dict[str, Any]:
        """Generate Blue Ocean Strategy"""
        
        system_prompt = f"""You are a Blue Ocean Strategy expert. Analyze the market and identify uncontested market space.
Report Language: {language}

Provide JSON with:
- current_red_ocean: description of current competitive space
- potential_blue_ocean: identified uncontested market space
- uncontest_space: specific opportunity description
- underserved_needs: list of 3-5 underserved customer needs
- eliminate: things to eliminate from industry standard
- reduce: things to reduce below industry standard
- raise: things to raise above industry standard
- create: new things to create that industry never offered
- strategic_move: recommended strategic move"""

        prompt = f"""Business: {business_profile.get('name', 'Unknown')}
Industry: {industry}

Business Profile:
{json.dumps(business_profile, indent=2)}

Competitors:
{json.dumps(competitors[:5], indent=2)}

Generate Blue Ocean Strategy in JSON format."""

        return await self.generate(
            prompt=prompt,
            system_prompt=system_prompt,
            temperature=0.5,
            response_format="json"
        )
    
    async def generate_content_strategy(
        self,
        business_profile: Dict,
        keywords: List[Dict],
        template: str = "general",
        language: str = "en"
    ) -> Dict[str, Any]:
        """Generate content strategy"""
        
        template_specific = {
            "saas": "Focus on product-led content, tutorials, case studies, and comparison content",
            "ecommerce": "Focus on product guides, buying guides, seasonal content, and category pages",
            "local": "Focus on local SEO content, community engagement, and service area pages",
            "agency": "Focus on portfolio showcases, case studies, and thought leadership",
            "course": "Focus on educational content, webinar promotions, and student success stories",
            "general": "Balance informational and commercial content"
        }
        
        system_prompt = f"""You are a content marketing strategist. Create a comprehensive content strategy.
Business Template: {template}
Template Focus: {template_specific.get(template, template_specific['general'])}
Report Language: {language}

Provide JSON with:
- pillars: list of 3-4 content pillars with name, description, keywords
- content_funnel:
  - tofu: list of 3 top-of-funnel content ideas
  - mofu: list of 3 middle-of-funnel content ideas
  - bofu: list of 3 bottom-of-funnel content ideas
- content_ideas: list of 10 specific content ideas with title, type, viral_hook, estimated_traffic
- social_posts: object with linkedin, twitter, instagram arrays of 3 posts each"""

        prompt = f"""Business Profile:
{json.dumps(business_profile, indent=2)}

Top Keywords:
{json.dumps(keywords[:20], indent=2)}

Generate content strategy in JSON format."""

        return await self.generate(
            prompt=prompt,
            system_prompt=system_prompt,
            temperature=0.6,
            response_format="json"
        )
    
    async def generate_growth_roadmap(
        self,
        business_profile: Dict,
        swot: Dict,
        action_items: List[str],
        template: str = "general",
        language: str = "en"
    ) -> Dict[str, Any]:
        """Generate 90-day growth roadmap"""
        
        system_prompt = f"""You are a growth strategist. Create a practical 90-day growth roadmap.
Business Template: {template}
Report Language: {language}

Provide JSON with:
- north_star_metric: object with metric, current, target, timeline, why_this_metric
- okrs: list of 3 OKRs with objective and key_results array
- experiments: list of 5 growth experiments with hypothesis, test, success_criteria, ice_score
- roadmap: array of 3 months, each with:
  - month: 1/2/3
  - theme: monthly theme
  - goals: list of 3-4 goals
  - tasks: list of 4-5 tasks with week, task, category, impact, effort"""

        prompt = f"""Business Profile:
{json.dumps(business_profile, indent=2)}

SWOT Analysis:
{json.dumps(swot, indent=2)}

Priority Actions:
{json.dumps(action_items[:10], indent=2)}

Generate 90-day growth roadmap in JSON format."""

        return await self.generate(
            prompt=prompt,
            system_prompt=system_prompt,
            temperature=0.5,
            response_format="json"
        )
    
    async def generate_executive_summary(
        self,
        domain: str,
        seo_score: int,
        business_profile: Dict,
        swot: Dict,
        competitors: List[Dict],
        language: str = "en"
    ) -> Dict[str, Any]:
        """Generate executive summary"""
        
        system_prompt = f"""You are a C-level marketing consultant. Write a concise executive summary.
Report Language: {language}

Provide JSON with:
- overview: 2-3 sentence overview
- key_findings: list of 5 most important findings
- top_opportunities: list of 3 biggest opportunities
- critical_issues: list of 3 critical issues to address
- quick_wins: list of 5 quick wins (can be done in 1 week)
- strategic_recommendations: list of 3 strategic recommendations"""

        prompt = f"""Domain: {domain}
SEO Score: {seo_score}/100

Business Profile:
{json.dumps(business_profile, indent=2)}

SWOT Analysis:
{json.dumps(swot, indent=2)}

Top Competitors:
{json.dumps([c.get('name') for c in competitors[:3]], indent=2)}

Generate executive summary in JSON format."""

        return await self.generate(
            prompt=prompt,
            system_prompt=system_prompt,
            temperature=0.4,
            response_format="json"
        )
    
    async def chat(
        self,
        message: str,
        history: List[Dict] = None,
        context: Dict = None
    ) -> Dict[str, Any]:
        """Chat with context from analysis (RAG-style)"""
        
        system_prompt = """You are a helpful marketing AI assistant. You help users understand their marketing analysis and provide actionable advice.

IMPORTANT RULES:
1. Only answer based on the provided context/report data
2. If asked about something not in the context, say "I don't have that information in your report"
3. Be specific and actionable
4. Reference specific data points when possible
5. Suggest next steps when appropriate"""

        # Build context string
        context_str = ""
        if context:
            context_str = f"\n\nReport Context:\n{json.dumps(context, indent=2)}"
        
        # Build conversation history
        history_str = ""
        if history:
            for msg in history[-10:]:  # Last 10 messages
                history_str += f"\n{msg['role'].upper()}: {msg['content']}"
        
        prompt = f"""{system_prompt}
{context_str}

Conversation History:{history_str}

USER: {message}

Provide a helpful response. If referencing report data, note which section it comes from."""

        result = await self.generate(
            prompt=prompt,
            temperature=0.7,
            max_tokens=2048
        )
        
        # Extract citations (simplified)
        citations = []
        if context:
            for section in ["seo", "business_profile", "swot", "competitors"]:
                if section in context and section.lower() in message.lower():
                    citations.append({
                        "section": section,
                        "relevance": 0.8
                    })
        
        return {
            "content": result.get("content"),
            "citations": citations,
            "confidence": 0.9 if context else 0.6,
            "model": result.get("model"),
            "tokens": result.get("tokens")
        }
    
    def _fallback_response(self, prompt: str) -> Dict[str, Any]:
        """Fallback response when API is not available"""
        logger.warning("Using fallback response (Gemini API not configured)")
        
        return {
            "content": {
                "message": "AI analysis requires Gemini API configuration",
                "note": "Please set GEMINI_API_KEY environment variable"
            },
            "model": "fallback",
            "tokens": 0
        }


# Content Generation Templates
CONTENT_TEMPLATES = {
    "blog_post": """Write a comprehensive blog post about: {topic}

Requirements:
- Length: 1500-2000 words
- Tone: {tone}
- Language: {language}
- Include: Introduction, 3-4 main sections with subheadings, conclusion
- Add actionable tips and examples
- Optimize for SEO with the target keyword

{context}

Output as JSON with: title, meta_description, content (in markdown), suggested_images""",

    "social_post": """Create engaging social media posts about: {topic}

Requirements:
- Tone: {tone}
- Language: {language}
- Create posts for: LinkedIn, Twitter, Instagram
- Include relevant hashtags
- Add call-to-action

{context}

Output as JSON with arrays for: linkedin, twitter, instagram (each with content, hashtags, best_time)""",

    "email_sequence": """Create an email marketing sequence about: {topic}

Requirements:
- Tone: {tone}
- Language: {language}
- Create 3-5 emails for a nurture sequence
- Include subject lines, preview text, body, CTA

{context}

Output as JSON array with: subject, preview_text, body, cta, send_day""",

    "ad_copy": """Create advertising copy for: {topic}

Requirements:
- Tone: {tone}
- Language: {language}
- Create variations for: Google Ads, Meta Ads
- Include headlines, descriptions, CTAs
- Focus on benefits and urgency

{context}

Output as JSON with: google_ads (array), meta_ads (array) each with headline, description, cta""",

    "landing_page": """Create landing page copy for: {topic}

Requirements:
- Tone: {tone}
- Language: {language}
- Include: Hero section, features, benefits, testimonials placeholder, CTA
- Focus on conversion optimization

{context}

Output as JSON with: hero_headline, hero_subheadline, features, benefits, cta_primary, cta_secondary""",

    "meta_description": """Create SEO meta descriptions for: {topic}

Requirements:
- Language: {language}
- Create 3 variations
- 150-160 characters each
- Include target keyword naturally
- Compelling and click-worthy

{context}

Output as JSON array with: description, character_count"""
}


class ContentService:
    """Service for content generation"""
    
    def __init__(self, gemini_service: GeminiService):
        self.gemini = gemini_service
    
    async def generate(
        self,
        content_type: str,
        prompt: str,
        tone: str = "professional",
        language: str = "en",
        context: Dict = None
    ) -> Dict[str, Any]:
        """Generate content based on type"""
        
        template = CONTENT_TEMPLATES.get(content_type, CONTENT_TEMPLATES["blog_post"])
        
        context_str = ""
        if context:
            context_str = f"Business Context:\n{json.dumps(context, indent=2)}"
        
        full_prompt = template.format(
            topic=prompt,
            tone=tone,
            language=language,
            context=context_str
        )
        
        result = await self.gemini.generate(
            prompt=full_prompt,
            temperature=0.7,
            response_format="json"
        )
        
        content = result.get("content", {})
        
        # Extract title if present
        title = None
        if isinstance(content, dict):
            title = content.get("title") or content.get("hero_headline") or prompt[:50]
        
        return {
            "title": title,
            "content": content,
            "model": result.get("model"),
            "tokens": result.get("tokens")
        }
