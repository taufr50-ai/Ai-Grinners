"""
============================================
GRINNERS AI - Analysis Service
============================================
Complete marketing analysis orchestration
"""

import logging
from typing import Dict, List, Optional, Callable
import asyncio

from services.gemini_service import GeminiService, ContentService
from services.scraper_service import ScraperService

logger = logging.getLogger("grinners-ai.analysis")


class AnalysisService:
    """Service for orchestrating complete marketing analysis"""
    
    def __init__(self, gemini: GeminiService, scraper: ScraperService):
        self.gemini = gemini
        self.scraper = scraper
    
    async def analyze_full(
        self,
        domain: str,
        template: str = "general",
        language: str = "en",
        max_pages: int = 20,
        include_competitors: bool = True,
        progress_callback: Callable[[str, int], None] = None
    ) -> Dict:
        """Run complete marketing analysis"""
        
        results = {
            "domain": domain,
            "template": template,
            "language": language
        }
        
        try:
            # Stage 1: Crawl website (0-30%)
            if progress_callback:
                progress_callback("Crawling website...", 5)
            
            crawl_data = self.scraper.crawl_site(
                domain,
                max_pages=max_pages,
                progress_callback=lambda stage, prog: progress_callback(stage, int(prog * 0.3)) if progress_callback else None
            )
            
            results["seo"] = self._process_seo_data(crawl_data)
            results["seo_score"] = crawl_data.get("summary", {}).get("average_seo_score", 0)
            
            if progress_callback:
                progress_callback("Website crawled", 30)
            
            # Get main page content for AI analysis
            main_page = self.scraper.fetch_page(domain)
            html_content = main_page.get("html", "") if main_page else ""
            
            # Stage 2: Business Profile Analysis (30-45%)
            if progress_callback:
                progress_callback("Analyzing business profile...", 35)
            
            business_result = await self.gemini.analyze_business(
                domain=domain,
                html_content=html_content,
                template=template,
                language=language
            )
            
            business_data = business_result.get("content", {})
            results["business_profile"] = business_data.get("business_profile", {})
            results["brand_archetype"] = business_data.get("brand_archetype", {})
            results["buyer_personas"] = business_data.get("buyer_personas", [])
            
            if progress_callback:
                progress_callback("Business profile analyzed", 45)
            
            # Stage 3: SWOT Analysis (45-55%)
            if progress_callback:
                progress_callback("Generating SWOT analysis...", 48)
            
            swot_result = await self.gemini.generate_swot(
                business_profile=results["business_profile"],
                seo_data=results["seo"],
                language=language
            )
            results["swot"] = swot_result.get("content", {})
            
            if progress_callback:
                progress_callback("SWOT analysis complete", 55)
            
            # Stage 4: Competitor Analysis (55-70%)
            competitors = []
            if include_competitors:
                if progress_callback:
                    progress_callback("Analyzing competitors...", 58)
                
                competitors = await self._analyze_competitors(
                    domain=domain,
                    industry=results["business_profile"].get("industry", ""),
                    language=language
                )
                results["competitors"] = competitors
                
                # Blue Ocean Strategy
                if progress_callback:
                    progress_callback("Generating Blue Ocean strategy...", 65)
                
                blue_ocean_result = await self.gemini.generate_blue_ocean(
                    business_profile=results["business_profile"],
                    competitors=competitors,
                    industry=results["business_profile"].get("industry", "general"),
                    language=language
                )
                results["blue_ocean"] = blue_ocean_result.get("content", {})
            
            if progress_callback:
                progress_callback("Competitor analysis complete", 70)
            
            # Stage 5: Content Strategy (70-80%)
            if progress_callback:
                progress_callback("Creating content strategy...", 72)
            
            content_result = await self.gemini.generate_content_strategy(
                business_profile=results["business_profile"],
                keywords=crawl_data.get("keywords", []),
                template=template,
                language=language
            )
            results["content_strategy"] = content_result.get("content", {})
            
            if progress_callback:
                progress_callback("Content strategy created", 80)
            
            # Stage 6: Growth Roadmap (80-90%)
            if progress_callback:
                progress_callback("Building growth roadmap...", 82)
            
            # Extract action items from SWOT
            action_items = []
            swot = results.get("swot", {})
            if swot.get("strategic_recommendations"):
                action_items.extend(swot["strategic_recommendations"])
            
            roadmap_result = await self.gemini.generate_growth_roadmap(
                business_profile=results["business_profile"],
                swot=results["swot"],
                action_items=action_items,
                template=template,
                language=language
            )
            results["growth_strategy"] = roadmap_result.get("content", {})
            
            if progress_callback:
                progress_callback("Growth roadmap created", 90)
            
            # Stage 7: Executive Summary (90-100%)
            if progress_callback:
                progress_callback("Generating executive summary...", 92)
            
            summary_result = await self.gemini.generate_executive_summary(
                domain=domain,
                seo_score=results["seo_score"],
                business_profile=results["business_profile"],
                swot=results["swot"],
                competitors=competitors[:3],
                language=language
            )
            results["executive_summary"] = summary_result.get("content", {})
            
            # Generate action items
            results["action_items"] = self._generate_action_items(results)
            
            if progress_callback:
                progress_callback("Analysis complete!", 100)
            
            return results
            
        except Exception as e:
            logger.error(f"Analysis failed: {str(e)}")
            raise
    
    def _process_seo_data(self, crawl_data: Dict) -> Dict:
        """Process crawl data into SEO report format"""
        return {
            "technical": {
                "score": crawl_data.get("summary", {}).get("average_seo_score", 0),
                "pages_crawled": crawl_data.get("total_pages", 0),
                "issues": crawl_data.get("issues", [])[:20],  # Top 20 issues
                "core_web_vitals": {
                    "lcp": {"value": "N/A", "status": "Unknown"},
                    "fid": {"value": "N/A", "status": "Unknown"},
                    "cls": {"value": "N/A", "status": "Unknown"}
                }
            },
            "top_keywords": crawl_data.get("keywords", [])[:20],
            "summary": crawl_data.get("summary", {}),
            "pages": [
                {
                    "url": p["url"],
                    "title": p["analysis"]["title"]["text"],
                    "score": p["analysis"]["overall_score"],
                    "word_count": p["analysis"]["content"]["word_count"]
                }
                for p in crawl_data.get("pages", [])[:10]
            ]
        }
    
    async def _analyze_competitors(
        self,
        domain: str,
        industry: str,
        language: str
    ) -> List[Dict]:
        """Analyze competitors (simplified - would need external API for real data)"""
        
        # In a real implementation, this would:
        # 1. Use a service like SEMrush, Ahrefs, or SimilarWeb API
        # 2. Search for industry competitors
        # 3. Crawl and analyze each competitor
        
        # For now, return placeholder structure
        # The AI will generate competitor analysis based on industry knowledge
        
        prompt = f"""Based on a business in the {industry} industry with domain {domain}, 
identify 3-5 likely competitors and analyze them.

For each competitor provide:
- name: Company name
- url: Website URL
- description: Brief description
- competitive_threat: high/medium/low
- strengths: list of 3 strengths
- weaknesses: list of 3 weaknesses
- what_to_steal: list of ideas to learn from them
- how_to_beat: strategy to compete with them

Return as JSON array."""

        result = await self.gemini.generate(
            prompt=prompt,
            temperature=0.5,
            response_format="json"
        )
        
        competitors = result.get("content", [])
        if isinstance(competitors, dict):
            competitors = competitors.get("competitors", [])
        
        return competitors if isinstance(competitors, list) else []
    
    def _generate_action_items(self, results: Dict) -> Dict:
        """Generate prioritized action items from analysis"""
        
        immediate = []
        short_term = []
        medium_term = []
        long_term = []
        
        # From SEO issues
        seo_issues = results.get("seo", {}).get("technical", {}).get("issues", [])
        for issue in seo_issues[:5]:
            if issue.get("severity") == "high":
                immediate.append(f"Fix: {issue.get('description', 'SEO issue')}")
            else:
                short_term.append(f"Address: {issue.get('description', 'SEO issue')}")
        
        # From SWOT
        swot = results.get("swot", {})
        if swot.get("quick_wins"):
            immediate.extend(swot["quick_wins"][:3])
        if swot.get("strategic_recommendations"):
            medium_term.extend(swot["strategic_recommendations"][:3])
        
        # From executive summary
        summary = results.get("executive_summary", {})
        if summary.get("quick_wins"):
            for qw in summary["quick_wins"][:3]:
                if qw not in immediate:
                    immediate.append(qw)
        if summary.get("top_opportunities"):
            for opp in summary["top_opportunities"][:3]:
                if opp not in short_term:
                    short_term.append(opp)
        
        # From growth strategy
        growth = results.get("growth_strategy", {})
        if growth.get("experiments"):
            for exp in growth["experiments"][:3]:
                exp_text = exp.get("hypothesis", str(exp)) if isinstance(exp, dict) else str(exp)
                medium_term.append(f"Test: {exp_text}")
        
        # Long term from Blue Ocean
        blue_ocean = results.get("blue_ocean", {})
        if blue_ocean.get("strategic_move"):
            long_term.append(blue_ocean["strategic_move"])
        if blue_ocean.get("create"):
            for item in blue_ocean["create"][:2]:
                long_term.append(f"Create: {item}")
        
        return {
            "immediate": immediate[:5],
            "short_term": short_term[:5],
            "medium_term": medium_term[:5],
            "long_term": long_term[:5]
        }


class QuickAnalysisService:
    """Service for quick, lightweight analysis"""
    
    def __init__(self, scraper: ScraperService):
        self.scraper = scraper
    
    def analyze_quick(self, domain: str) -> Dict:
        """Run quick SEO analysis (no AI)"""
        
        page = self.scraper.fetch_page(domain)
        if not page:
            return {"error": "Could not fetch page"}
        
        seo_data = self.scraper.analyze_page_seo(page["html"], domain)
        keywords = self.scraper.extract_keywords(page["html"])
        social = self.scraper.find_social_accounts(page["html"], domain)
        
        return {
            "domain": domain,
            "seo": seo_data,
            "keywords": keywords[:10],
            "social_accounts": social,
            "load_time": page.get("load_time"),
            "status_code": page.get("status_code")
        }
