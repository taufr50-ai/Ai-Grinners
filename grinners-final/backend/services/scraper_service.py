"""
============================================
GRINNERS AI - Scraper Service
============================================
Web scraping and SEO analysis
"""

import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
import time
from typing import Dict, List, Set, Optional
import re
import logging
from concurrent.futures import ThreadPoolExecutor, as_completed
import random

logger = logging.getLogger("grinners-ai.scraper")

# User agents rotation
USER_AGENTS = [
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0',
]


class ScraperService:
    """Service for web scraping and SEO analysis"""
    
    def __init__(self, timeout: int = 20, max_retries: int = 2):
        self.timeout = timeout
        self.max_retries = max_retries
        self.session = requests.Session()
    
    def _get_headers(self) -> Dict[str, str]:
        return {
            'User-Agent': random.choice(USER_AGENTS),
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
        }
    
    def fetch_page(self, url: str) -> Optional[Dict]:
        """Fetch a single page"""
        if not url.startswith('http'):
            url = f'https://{url}'
        
        for attempt in range(self.max_retries):
            try:
                response = self.session.get(
                    url,
                    headers=self._get_headers(),
                    timeout=self.timeout,
                    allow_redirects=True
                )
                
                return {
                    'url': response.url,
                    'status_code': response.status_code,
                    'html': response.text,
                    'headers': dict(response.headers),
                    'load_time': response.elapsed.total_seconds()
                }
            except requests.RequestException as e:
                logger.warning(f"Attempt {attempt + 1} failed for {url}: {str(e)}")
                if attempt < self.max_retries - 1:
                    time.sleep(1)
        
        return None
    
    def analyze_page_seo(self, html: str, url: str) -> Dict:
        """Analyze page for SEO metrics"""
        soup = BeautifulSoup(html, 'lxml')
        
        # Title analysis
        title_tag = soup.find('title')
        title_text = title_tag.text.strip() if title_tag else ""
        title_length = len(title_text)
        title_score = 100 if 30 <= title_length <= 60 else (50 if title_text else 0)
        
        # Meta description
        meta_desc = soup.find('meta', attrs={'name': 'description'})
        desc_text = meta_desc.get('content', '') if meta_desc else ""
        desc_length = len(desc_text)
        desc_score = 100 if 120 <= desc_length <= 160 else (50 if desc_text else 0)
        
        # Headers
        h1_tags = soup.find_all('h1')
        h2_tags = soup.find_all('h2')
        h3_tags = soup.find_all('h3')
        headers_score = 100 if len(h1_tags) == 1 else (50 if h1_tags else 0)
        
        # Images
        images = soup.find_all('img')
        images_with_alt = [img for img in images if img.get('alt')]
        alt_coverage = round((len(images_with_alt) / len(images) * 100) if images else 100, 1)
        
        # Links
        all_links = soup.find_all('a', href=True)
        internal_links = []
        external_links = []
        base_domain = urlparse(url).netloc
        
        for link in all_links:
            href = link['href']
            full_url = urljoin(url, href)
            link_domain = urlparse(full_url).netloc
            
            if link_domain == base_domain:
                internal_links.append(full_url)
            elif link_domain:
                external_links.append(full_url)
        
        # Content analysis
        text = soup.get_text(separator=' ', strip=True)
        words = text.split()
        word_count = len(words)
        
        # Technical SEO
        has_schema = bool(soup.find('script', type='application/ld+json'))
        viewport = soup.find('meta', attrs={'name': 'viewport'})
        mobile_friendly = bool(viewport)
        canonical = soup.find('link', rel='canonical')
        has_canonical = bool(canonical)
        og_tags = soup.find_all('meta', property=re.compile(r'^og:'))
        has_og = len(og_tags) > 0
        twitter_tags = soup.find_all('meta', attrs={'name': re.compile(r'^twitter:')})
        has_twitter = len(twitter_tags) > 0
        
        # Calculate overall score
        overall_score = round((
            title_score * 0.15 +
            desc_score * 0.15 +
            headers_score * 0.10 +
            alt_coverage * 0.10 +
            (100 if has_schema else 0) * 0.10 +
            (100 if mobile_friendly else 0) * 0.10 +
            (100 if has_canonical else 0) * 0.10 +
            (100 if has_og else 0) * 0.05 +
            (100 if has_twitter else 0) * 0.05 +
            min(100, (word_count / 1000) * 50) * 0.10
        ))
        
        return {
            'title': {
                'text': title_text,
                'length': title_length,
                'score': title_score,
                'recommendation': self._get_title_recommendation(title_text)
            },
            'meta_description': {
                'text': desc_text,
                'length': desc_length,
                'score': desc_score,
                'recommendation': self._get_desc_recommendation(desc_text)
            },
            'headers': {
                'h1_count': len(h1_tags),
                'h2_count': len(h2_tags),
                'h3_count': len(h3_tags),
                'h1_texts': [h1.text.strip() for h1 in h1_tags][:3],
                'h2_texts': [h2.text.strip() for h2 in h2_tags][:5],
                'score': headers_score
            },
            'images': {
                'total': len(images),
                'with_alt': len(images_with_alt),
                'without_alt': len(images) - len(images_with_alt),
                'alt_coverage': alt_coverage
            },
            'links': {
                'internal_count': len(set(internal_links)),
                'external_count': len(set(external_links)),
                'internal_sample': list(set(internal_links))[:10],
                'external_sample': list(set(external_links))[:5]
            },
            'content': {
                'word_count': word_count,
                'reading_time': round(word_count / 200),  # minutes
            },
            'technical': {
                'has_schema': has_schema,
                'has_canonical': has_canonical,
                'mobile_friendly': mobile_friendly,
                'has_open_graph': has_og,
                'has_twitter_cards': has_twitter,
                'og_tags_count': len(og_tags),
            },
            'overall_score': overall_score
        }
    
    def _get_title_recommendation(self, title: str) -> str:
        if not title:
            return "Missing title tag - add a descriptive title"
        if len(title) < 30:
            return f"Title too short ({len(title)} chars) - aim for 50-60 characters"
        if len(title) > 60:
            return f"Title too long ({len(title)} chars) - trim to under 60 characters"
        return "Title length is optimal"
    
    def _get_desc_recommendation(self, desc: str) -> str:
        if not desc:
            return "Missing meta description - add a compelling description"
        if len(desc) < 120:
            return f"Description too short ({len(desc)} chars) - aim for 150-160 characters"
        if len(desc) > 160:
            return f"Description too long ({len(desc)} chars) - trim to under 160 characters"
        return "Meta description length is optimal"
    
    def extract_keywords(self, html: str, max_keywords: int = 20) -> List[Dict]:
        """Extract keywords from page content"""
        soup = BeautifulSoup(html, 'lxml')
        
        # Get text content
        for tag in soup(['script', 'style', 'nav', 'footer', 'header']):
            tag.decompose()
        
        text = soup.get_text(separator=' ', strip=True).lower()
        
        # Simple keyword extraction (word frequency)
        words = re.findall(r'\b[a-z]{4,}\b', text)
        
        # Filter common words
        stop_words = {
            'this', 'that', 'with', 'from', 'have', 'been', 'will', 'would',
            'could', 'should', 'about', 'their', 'there', 'they', 'what',
            'which', 'when', 'where', 'your', 'more', 'some', 'also', 'just',
            'only', 'other', 'than', 'then', 'into', 'over', 'such', 'most',
            'very', 'after', 'before', 'being', 'between', 'both', 'each',
            'https', 'http', 'www', 'com', 'org', 'html', 'page', 'click'
        }
        
        word_freq = {}
        for word in words:
            if word not in stop_words:
                word_freq[word] = word_freq.get(word, 0) + 1
        
        # Sort by frequency and get top keywords
        sorted_keywords = sorted(word_freq.items(), key=lambda x: x[1], reverse=True)
        
        keywords = []
        for word, freq in sorted_keywords[:max_keywords]:
            # Estimate intent based on word
            intent = self._estimate_intent(word)
            keywords.append({
                'term': word,
                'frequency': freq,
                'intent': intent,
                'volume': 'Analyzing...',  # Would need external API
                'difficulty': 'Medium'
            })
        
        return keywords
    
    def _estimate_intent(self, keyword: str) -> str:
        """Estimate search intent based on keyword"""
        transactional = ['buy', 'price', 'cost', 'cheap', 'deal', 'discount', 'order', 'purchase', 'shop']
        commercial = ['best', 'top', 'review', 'compare', 'vs', 'alternative', 'recommended']
        navigational = ['login', 'sign', 'account', 'contact', 'support', 'help']
        
        keyword_lower = keyword.lower()
        
        if any(t in keyword_lower for t in transactional):
            return 'transactional'
        if any(c in keyword_lower for c in commercial):
            return 'commercial'
        if any(n in keyword_lower for n in navigational):
            return 'navigational'
        return 'informational'
    
    def crawl_site(self, domain: str, max_pages: int = 20, progress_callback=None) -> Dict:
        """Crawl multiple pages of a website"""
        if not domain.startswith('http'):
            domain = f'https://{domain}'
        
        base_domain = urlparse(domain).netloc
        visited: Set[str] = set()
        to_visit: List[str] = [domain]
        pages: List[Dict] = []
        
        while to_visit and len(visited) < max_pages:
            url = to_visit.pop(0)
            
            if url in visited:
                continue
            
            visited.add(url)
            
            if progress_callback:
                progress = int((len(visited) / max_pages) * 50)  # 0-50%
                progress_callback(f"Crawling page {len(visited)}/{max_pages}", progress)
            
            page_data = self.fetch_page(url)
            if not page_data or page_data['status_code'] != 200:
                continue
            
            # Analyze SEO
            seo_data = self.analyze_page_seo(page_data['html'], url)
            
            pages.append({
                'url': url,
                'status_code': page_data['status_code'],
                'load_time': page_data['load_time'],
                'analysis': seo_data
            })
            
            # Find more links to crawl
            soup = BeautifulSoup(page_data['html'], 'lxml')
            for link in soup.find_all('a', href=True):
                href = link['href']
                full_url = urljoin(url, href)
                link_domain = urlparse(full_url).netloc
                
                if link_domain == base_domain and full_url not in visited:
                    # Clean URL
                    full_url = full_url.split('#')[0].split('?')[0]
                    if full_url not in to_visit and full_url not in visited:
                        to_visit.append(full_url)
            
            # Rate limiting
            time.sleep(0.5)
        
        # Aggregate results
        if not pages:
            return {
                'domain': domain,
                'total_pages': 0,
                'error': 'Could not crawl any pages'
            }
        
        # Calculate site-wide metrics
        avg_score = sum(p['analysis']['overall_score'] for p in pages) / len(pages)
        avg_word_count = sum(p['analysis']['content']['word_count'] for p in pages) / len(pages)
        total_images = sum(p['analysis']['images']['total'] for p in pages)
        images_without_alt = sum(p['analysis']['images']['without_alt'] for p in pages)
        
        # Get all keywords
        all_keywords = []
        for page in pages:
            page_data = self.fetch_page(page['url'])
            if page_data:
                keywords = self.extract_keywords(page_data['html'])
                all_keywords.extend(keywords)
        
        # Dedupe and sort keywords
        keyword_freq = {}
        for kw in all_keywords:
            term = kw['term']
            if term in keyword_freq:
                keyword_freq[term]['frequency'] += kw['frequency']
            else:
                keyword_freq[term] = kw
        
        top_keywords = sorted(
            keyword_freq.values(),
            key=lambda x: x['frequency'],
            reverse=True
        )[:30]
        
        return {
            'domain': domain,
            'total_pages': len(pages),
            'pages': pages,
            'summary': {
                'average_seo_score': round(avg_score),
                'average_word_count': round(avg_word_count),
                'total_images': total_images,
                'images_without_alt': images_without_alt,
                'alt_coverage': round((1 - images_without_alt / total_images) * 100 if total_images else 100, 1)
            },
            'keywords': top_keywords,
            'issues': self._identify_issues(pages)
        }
    
    def _identify_issues(self, pages: List[Dict]) -> List[Dict]:
        """Identify SEO issues across pages"""
        issues = []
        
        for page in pages:
            analysis = page['analysis']
            url = page['url']
            
            # Title issues
            if not analysis['title']['text']:
                issues.append({
                    'type': 'missing_title',
                    'severity': 'high',
                    'url': url,
                    'description': 'Page is missing a title tag'
                })
            elif analysis['title']['score'] < 100:
                issues.append({
                    'type': 'title_length',
                    'severity': 'medium',
                    'url': url,
                    'description': analysis['title']['recommendation']
                })
            
            # Meta description issues
            if not analysis['meta_description']['text']:
                issues.append({
                    'type': 'missing_meta_description',
                    'severity': 'high',
                    'url': url,
                    'description': 'Page is missing a meta description'
                })
            
            # H1 issues
            if analysis['headers']['h1_count'] == 0:
                issues.append({
                    'type': 'missing_h1',
                    'severity': 'high',
                    'url': url,
                    'description': 'Page is missing an H1 tag'
                })
            elif analysis['headers']['h1_count'] > 1:
                issues.append({
                    'type': 'multiple_h1',
                    'severity': 'medium',
                    'url': url,
                    'description': f'Page has {analysis["headers"]["h1_count"]} H1 tags (should have 1)'
                })
            
            # Image alt issues
            if analysis['images']['without_alt'] > 0:
                issues.append({
                    'type': 'missing_alt',
                    'severity': 'medium',
                    'url': url,
                    'description': f'{analysis["images"]["without_alt"]} images missing alt text'
                })
            
            # Technical issues
            if not analysis['technical']['has_schema']:
                issues.append({
                    'type': 'missing_schema',
                    'severity': 'low',
                    'url': url,
                    'description': 'No structured data (Schema.org) found'
                })
            
            if not analysis['technical']['has_canonical']:
                issues.append({
                    'type': 'missing_canonical',
                    'severity': 'medium',
                    'url': url,
                    'description': 'Missing canonical tag'
                })
        
        # Sort by severity
        severity_order = {'high': 0, 'medium': 1, 'low': 2}
        issues.sort(key=lambda x: severity_order.get(x['severity'], 3))
        
        return issues
    
    def find_social_accounts(self, html: str, domain: str) -> Dict[str, str]:
        """Find social media accounts linked from the website"""
        soup = BeautifulSoup(html, 'lxml')
        
        social_patterns = {
            'facebook': r'facebook\.com/([^/?]+)',
            'twitter': r'(?:twitter|x)\.com/([^/?]+)',
            'instagram': r'instagram\.com/([^/?]+)',
            'linkedin': r'linkedin\.com/(?:company|in)/([^/?]+)',
            'youtube': r'youtube\.com/(?:c|channel|user)/([^/?]+)',
            'tiktok': r'tiktok\.com/@([^/?]+)',
        }
        
        social_accounts = {}
        
        for link in soup.find_all('a', href=True):
            href = link['href']
            for platform, pattern in social_patterns.items():
                match = re.search(pattern, href)
                if match:
                    social_accounts[platform] = match.group(1)
        
        return social_accounts
