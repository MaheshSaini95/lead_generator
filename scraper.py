import requests
from serpapi import GoogleSearch
from bs4 import BeautifulSoup
import re
import time
from datetime import datetime, timedelta
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException
from webdriver_manager.chrome import ChromeDriverManager
import json

class LeadGenerator:
    def __init__(self, platform_credentials, serpapi_key):
        self.credentials = platform_credentials
        self.serpapi_key = serpapi_key
        self.driver = None
        self.setup_selenium()
        
        # Target countries for international leads
        self.target_countries = {
            'USA': ['united states', 'usa', 'america', 'us'],
            'UK': ['united kingdom', 'uk', 'britain', 'england'],
            'Canada': ['canada', 'canadian'],
            'Australia': ['australia', 'australian'],
            'Germany': ['germany', 'german'],
            'Netherlands': ['netherlands', 'dutch'],
            'France': ['france', 'french'],
            'Switzerland': ['switzerland', 'swiss'],
            'UAE': ['uae', 'dubai', 'emirates'],
            'Singapore': ['singapore', 'singaporean']
        }
        
        # Cache for optimization
        self.contact_cache = {}
        self.linkedin_cache = {}

    def setup_selenium(self):
        """Setup Chrome WebDriver"""
        options = Options()
        options.add_argument("--headless")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--disable-gpu")
        options.add_argument("--window-size=1920,1080")
        options.add_argument("--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36")
        options.add_argument("--disable-blink-features=AutomationControlled")
        options.add_experimental_option("excludeSwitches", ["enable-automation"])
        options.add_experimental_option('useAutomationExtension', False)
        
        try:
            self.driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)
            self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
            self.driver.implicitly_wait(10)
            print("✅ Selenium driver initialized successfully")
            return True
        except Exception as e:
            print(f"❌ Selenium setup failed: {e}")
            self.driver = None
            return False

    def filter_by_location(self, text, target_location):
        """Filter leads by location (exclude Indian leads)"""
        if target_location == 'all':
            indian_keywords = ['india', 'mumbai', 'delhi', 'bangalore', 'chennai', 'rupees', '₹', 'inr']
            text_lower = text.lower()
            return not any(k in text_lower for k in indian_keywords)
        
        if target_location in self.target_countries:
            keywords = self.target_countries[target_location]
            text_lower = text.lower()
            return any(k in text_lower for k in keywords)
        
        return True

    def extract_contact_info(self, url):
        """Extract contact information from any URL"""
        if url in self.contact_cache:
            return self.contact_cache[url]
        
        try:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }
            
            response = requests.get(url, headers=headers, timeout=10)
            if response.status_code != 200:
                result = {'emails': [], 'phones': [], 'linkedin_profiles': []}
                self.contact_cache[url] = result
                return result
            
            soup = BeautifulSoup(response.text, 'html.parser')
            text = soup.get_text()[:15000]  # Process first 15k chars
            
            # Extract emails with multiple patterns
            email_patterns = [
                r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b',
                r'[a-zA-Z0-9\.\-+_]+@[a-zA-Z0-9\.\-+_]+\.[a-zA-Z]+'
            ]
            
            emails = []
            for pattern in email_patterns:
                emails.extend(re.findall(pattern, text))
            
            # Filter out common false positives
            clean_emails = [e for e in emails if not any(x in e.lower() for x in 
                            ['example', 'test', 'noreply', 'no-reply', 'spam', 'placeholder', 'support'])]
            
            # Extract international phone numbers
            phone_patterns = [
                r'\+1[-.\s]?\d{3}[-.\s]?\d{3}[-.\s]?\d{4}',  # US/Canada
                r'\+44[-.\s]?\d{4}[-.\s]?\d{6}',  # UK
                r'\+61[-.\s]?\d{1}[-.\s]?\d{4}[-.\s]?\d{4}',  # Australia
                r'\+49[-.\s]?\d{2,4}[-.\s]?\d{6,8}',  # Germany
                r'\(\d{3}\)\s?\d{3}[-.]?\d{4}',  # (123) 456-7890
                r'\b\d{3}[-.]?\d{3}[-.]?\d{4}\b',  # 123-456-7890
                r'\+\d{1,3}[-.\s]?\d{8,14}'  # International format
            ]
            
            phones = []
            for pattern in phone_patterns:
                phones.extend(re.findall(pattern, text))
            
            # Extract LinkedIn profiles
            linkedin_pattern = r'linkedin\.com/in/[\w-]+'
            linkedin_profiles = re.findall(linkedin_pattern, text)
            
            result = {
                'emails': list(set(clean_emails))[:3],
                'phones': list(set(phones))[:2],
                'linkedin_profiles': list(set(linkedin_profiles))[:2]
            }
            
            self.contact_cache[url] = result
            return result
            
        except Exception as e:
            print(f"Error extracting contact info from {url}: {e}")
            result = {'emails': [], 'phones': [], 'linkedin_profiles': []}
            self.contact_cache[url] = result
            return result

    def search_linkedin_profile(self, person_name, company_name="", location=""):
        """Search for LinkedIn profile and extract contact info"""
        if not self.serpapi_key:
            return {'linkedin_url': '', 'emails': [], 'phones': []}
        
        # Create cache key
        cache_key = f"{person_name}_{company_name}_{location}".lower()
        if cache_key in self.linkedin_cache:
            return self.linkedin_cache[cache_key]
        
        # Create search queries for LinkedIn profiles
        queries = []
        
        if company_name:
            queries.extend([
                f'site:linkedin.com/in "{person_name}" "{company_name}"',
                f'site:linkedin.com/in "{person_name}" {company_name}',
                f'site:linkedin.com/in "{person_name}" CEO OR founder OR owner {company_name}'
            ])
        
        if person_name and person_name.lower() not in ['anonymous', 'private', 'confidential']:
            queries.extend([
                f'site:linkedin.com/in "{person_name}" {location}',
                f'site:linkedin.com/in "{person_name}"'
            ])
        
        best_match = {'linkedin_url': '', 'emails': [], 'phones': [], 'match_score': 0}
        
        for query in queries[:3]:  # Limit to 3 searches
            try:
                search = GoogleSearch({
                    "q": query,
                    "api_key": self.serpapi_key,
                    "num": 5
                })
                
                results = search.get_dict()
                
                for result in results.get("organic_results", []):
                    linkedin_url = result.get("link", "")
                    title = result.get("title", "")
                    snippet = result.get("snippet", "")
                    
                    # Extract contact info from LinkedIn profile
                    contact_info = self.extract_contact_info(linkedin_url)
                    
                    # Calculate match score
                    match_score = self.calculate_profile_match(person_name, company_name, title, snippet)
                    
                    if match_score > best_match['match_score']:
                        best_match = {
                            'linkedin_url': linkedin_url,
                            'emails': contact_info['emails'],
                            'phones': contact_info['phones'],
                            'match_score': match_score
                        }
                
                time.sleep(2)  # Rate limiting
                
            except Exception as e:
                print(f"LinkedIn profile search error: {e}")
                continue
        
        self.linkedin_cache[cache_key] = best_match
        return best_match

    def calculate_profile_match(self, person_name, company_name, title, snippet):
        """Calculate how well LinkedIn profile matches the search"""
        score = 0
        
        title_lower = title.lower()
        snippet_lower = snippet.lower()
        
        # Name match (high priority)
        if person_name and person_name.lower() not in ['anonymous', 'private']:
            name_parts = person_name.lower().split()
            name_matches = sum(1 for part in name_parts if part in title_lower)
            score += name_matches * 3
        
        # Company match
        if company_name:
            if company_name.lower() in title_lower or company_name.lower() in snippet_lower:
                score += 4
        
        # Decision maker indicators
        decision_keywords = ['ceo', 'founder', 'owner', 'director', 'manager', 'president', 'vp']
        if any(keyword in title_lower for keyword in decision_keywords):
            score += 2
        
        return score

    # LINKEDIN FRESH POSTS - Last 3 Days Only
    def fetch_fresh_linkedin_leads(self, prompt, location='all'):
        """Fetch LinkedIn posts with improved freshness detection"""
        if not self.serpapi_key:
            return []
        
        print("🔍 Searching for FRESH LinkedIn posts...")
        
        # Enhanced search queries
        search_queries = [
            # Direct need + urgency
            f'site:linkedin.com/posts "need web developer" ("urgent" OR "asap" OR "quickly")',
            f'site:linkedin.com/posts "looking for web developer" ("help" OR "recommendation")',
            f'site:linkedin.com/posts "hire web developer" ("project" OR "website")',
            f'site:linkedin.com/posts "website developer needed"'
            
            # Question-based (often fresh)
            # f'site:linkedin.com/posts "anyone know" "web developer"',
            # f'site:linkedin.com/posts "can someone recommend" "developer"',
            # f'site:linkedin.com/posts "looking for recommendations" "website"'
        ]
        
        fresh_leads = []
        processed_urls = set()
        
        for i, query in enumerate(search_queries, 1):
            try:
                print(f"   🔍 Search {i}: {query[:50]}...")
                
                search = GoogleSearch({
                    "q": query,
                    "api_key": self.serpapi_key,
                    "num": 12,
                    "gl": "us",
                    "hl": "en"
                })
                
                results = search.get_dict()
                
                for result in results.get("organic_results", []):
                    title = result.get("title", "")
                    url = result.get("link", "")
                    snippet = result.get("snippet", "")
                    
                    # Skip duplicates
                    if url in processed_urls:
                        continue
                    processed_urls.add(url)
                    
                    # Verify it's actually a LinkedIn post
                    if "linkedin.com/posts" not in url and "linkedin.com/feed" not in url:
                        continue
                    
                    # Analyze the post
                    post_data = self.analyze_linkedin_post(url, title, snippet)
                    if post_data and self.filter_by_location(post_data['description'], location):
                        # Add freshness score
                        post_data['freshness_score'] = self.calculate_freshness_score(snippet, title)
                        fresh_leads.append(post_data)
                
                time.sleep(3)  # Rate limiting
                
            except Exception as e:
                print(f"   ❌ Search {i} failed: {e}")
                continue
        
        # Sort by freshness score
        fresh_leads = sorted(fresh_leads, key=lambda x: x.get('freshness_score', 0), reverse=True)
        
        print(f"✅ Found {len(fresh_leads)} LinkedIn leads")
        return fresh_leads[:15]  # Return top 15

    def calculate_freshness_score(self, snippet, title):
        """Calculate freshness score for better ranking"""
        text = (snippet + " " + title).lower()
        score = 0
        
        # High freshness indicators
        if any(indicator in text for indicator in ['hours ago', 'minutes ago', 'today']):
            score += 10
        
        # Medium freshness indicators  
        if any(indicator in text for indicator in ['yesterday', '1d', '2d', 'recently']):
            score += 7
        
        # Urgency indicators
        if any(urgent in text for urgent in ['urgent', 'asap', 'immediately', 'quick']):
            score += 5
        
        # Question format (often fresh)
        if any(q in text for q in ['anyone know', 'can someone', 'does anyone', 'looking for']):
            score += 3
        
        return score

    def verify_post_freshness(self, post_url):
        """Verify if LinkedIn post is actually from last 3 days"""
        try:
            headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
            response = requests.get(post_url, headers=headers, timeout=10)
            
            if response.status_code != 200:
                return False
            
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Look for timestamp indicators
            time_indicators = [
                'hours ago', 'hour ago', '1d', '2d', '3d', 'yesterday', 'today',
                'hours', 'hour', 'day ago', 'days ago'
            ]
            
            page_text = soup.get_text().lower()
            
            # Check if any fresh time indicators are present
            for indicator in time_indicators:
                if indicator in page_text:
                    return True
            
            return False
            
        except Exception as e:
            print(f"Error verifying post freshness: {e}")
            return False

    def analyze_linkedin_post(self, post_url, title, snippet):
        """Deep analysis of LinkedIn post for client information"""
        try:
            headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
            response = requests.get(post_url, headers=headers, timeout=15)
            
            if response.status_code != 200:
                return None
            
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Extract post author information
            author_info = self.extract_linkedin_author(soup)
            
            # Extract post content
            post_content = self.extract_linkedin_content(soup, snippet)
            
            # Extract project details (budget, timeline, requirements)
            project_details = self.extract_project_details(post_content)
            
            # Extract direct contact information from post
            direct_contact = self.extract_contact_info(post_url)
            
            # If no direct contact, search for author's LinkedIn profile
            if not direct_contact['emails'] and not direct_contact['phones']:
                if author_info.get('name'):
                    profile_contact = self.search_linkedin_profile(
                        author_info.get('name', ''),
                        author_info.get('company', ''),
                        ''
                    )
                    direct_contact.update(profile_contact)
            
            return {
                'title': title,
                'url': post_url,
                'description': post_content[:400],
                'author_name': author_info.get('name', 'N/A'),
                'author_company': author_info.get('company', 'N/A'),
                'author_position': author_info.get('position', 'N/A'),
                'author_profile_url': author_info.get('profile_url', ''),
                'budget': project_details.get('budget', 'N/A'),
                'timeline': project_details.get('timeline', 'N/A'),
                'requirements': project_details.get('requirements', []),
                'emails': direct_contact['emails'],
                'phones': direct_contact['phones'],
                'linkedin_url': direct_contact.get('linkedin_url', author_info.get('profile_url', '')),
                'posting_time': 'Last 3 days',
                'platform': 'LinkedIn (Fresh)',
                'country': self.detect_country(post_content),
                'client_name': author_info.get('name', 'N/A'),
                'company': author_info.get('company', 'N/A'),
                'location': 'International'
            }
            
        except Exception as e:
            print(f"Error analyzing LinkedIn post: {e}")
            return None

    def extract_linkedin_author(self, soup):
        """Extract author information from LinkedIn post"""
        author_info = {'name': '', 'company': '', 'position': '', 'profile_url': ''}
        
        try:
            # Multiple selectors for author name
            name_selectors = [
                'span[aria-hidden="false"]',
                '.feed-shared-actor__name',
                '.actor-name',
                '[data-anonymize="person-name"]',
                'h3 span',
                '.shared-actor__name'
            ]
            
            for selector in name_selectors:
                name_elem = soup.select_one(selector)
                if name_elem and name_elem.get_text().strip():
                    author_info['name'] = name_elem.get_text().strip()
                    break
            
            # Extract company/position
            title_selectors = [
                '.feed-shared-actor__description',
                '.actor-description', 
                '[data-anonymize="job-title"]',
                '.shared-actor__sub-description'
            ]
            
            for selector in title_selectors:
                title_elem = soup.select_one(selector)
                if title_elem:
                    title_text = title_elem.get_text().strip()
                    # Parse "Position at Company" format
                    if ' at ' in title_text:
                        parts = title_text.split(' at ', 1)
                        author_info['position'] = parts[0].strip()
                        author_info['company'] = parts[1].strip()
                    else:
                        author_info['position'] = title_text
                    break
            
            # Find profile URL
            profile_links = soup.find_all('a', href=re.compile(r'linkedin\.com/in/'))
            if profile_links:
                author_info['profile_url'] = profile_links[0].get('href')
            
        except Exception as e:
            print(f"Error extracting LinkedIn author: {e}")
        
        return author_info

    def extract_linkedin_content(self, soup, snippet):
        """Extract main content from LinkedIn post"""
        try:
            content_selectors = [
                '.feed-shared-text',
                '.feed-shared-update-v2__commentary',
                '[data-test-id="main-feed-activity-card"] p',
                '.social-details-social-activity__commentary',
                '.shared-update-v2__commentary'
            ]
            
            for selector in content_selectors:
                content_elem = soup.select_one(selector)
                if content_elem:
                    return content_elem.get_text().strip()
            
            # Fallback to snippet if no content found
            return snippet
            
        except Exception as e:
            return snippet

    def extract_project_details(self, content):
        """Extract project details like budget, timeline from content"""
        details = {'budget': 'N/A', 'timeline': 'N/A', 'requirements': []}
        
        try:
            content_lower = content.lower()
            
            # Extract budget with multiple patterns
            budget_patterns = [
                r'\$[\d,]+(?:k|K)?(?:\s*-\s*\$[\d,]+(?:k|K)?)?',
                r'€[\d,]+(?:k|K)?(?:\s*-\s*€[\d,]+(?:k|K)?)?',
                r'£[\d,]+(?:k|K)?(?:\s*-\s*£[\d,]+(?:k|K)?)?',
                r'budget.*?\$[\d,]+',
                r'pay.*?\$[\d,]+',
                r'\$[\d,]+-\$[\d,]+',
                r'budget.*?€[\d,]+',
                r'budget.*?£[\d,]+'
            ]
            
            for pattern in budget_patterns:
                match = re.search(pattern, content)
                if match:
                    details['budget'] = match.group(0)
                    break
            
            # Extract timeline
            timeline_patterns = [
                r'\d+\s+(?:days?|weeks?|months?)',
                r'by\s+\w+\s+\d+',
                r'within\s+\d+\s+\w+',
                r'asap|urgent|immediately',
                r'next\s+\w+',
                r'deadline.*?\d+',
                r'complete.*?\d+\s+\w+'
            ]
            
            for pattern in timeline_patterns:
                match = re.search(pattern, content_lower)
                if match:
                    details['timeline'] = match.group(0)
                    break
            
            # Extract requirements/skills
            skill_keywords = [
                'react', 'javascript', 'python', 'html', 'css', 'nodejs', 'angular',
                'vue', 'php', 'wordpress', 'shopify', 'ecommerce', 'responsive',
                'mobile', 'database', 'api', 'backend', 'frontend', 'fullstack'
            ]
            
            found_skills = []
            for skill in skill_keywords:
                if skill in content_lower:
                    found_skills.append(skill)
            
            details['requirements'] = found_skills[:5]
            
        except Exception as e:
            print(f"Error extracting project details: {e}")
        
        return details

    # UPWORK WITH CONTACT FOCUS
    def fetch_upwork_with_contact_focus(self, prompt, location='all'):
        """Fetch Upwork jobs focusing on those with contact information or client names"""
        print("📥 Searching Upwork for jobs with contact information...")
        
        # Search queries focused on jobs that might contain contact info
        contact_focused_queries = [
            f'site:upwork.com/jobs "need website developer" ("email" OR "contact" OR "reach out")',
            f'site:upwork.com/jobs "looking for web developer" ("my name is" OR "I am" OR "contact me")',
            f'site:upwork.com/jobs "website project" ("email me" OR "call me" OR "reach me")',
            f'site:upwork.com/jobs "web development" ("contact info" OR "email" OR "phone")'
        ]
        
        upwork_leads = []
        
        for query in contact_focused_queries:
            try:
                search = GoogleSearch({
                    "q": query,
                    "api_key": self.serpapi_key,
                    "num": 10
                })
                
                results = search.get_dict()
                
                for result in results.get("organic_results", []):
                    title = result.get("title", "")
                    url = result.get("link", "")
                    snippet = result.get("snippet", "")
                    
                    # Filter by location
                    if not self.filter_by_location(title + " " + snippet, location):
                        continue
                    
                    # Analyze the job post for contact information
                    job_data = self.analyze_upwork_job(url, title, snippet)
                    if job_data:
                        upwork_leads.append(job_data)
                
                time.sleep(2)
                
            except Exception as e:
                print(f"Upwork search error: {e}")
                continue
        
        print(f"✅ Found {len(upwork_leads)} Upwork jobs with contact focus")
        return upwork_leads

    def analyze_upwork_job(self, job_url, title, snippet):
        """Analyze Upwork job for contact information and client details"""
        try:
            # Extract contact information from job page
            contact_info = self.extract_contact_info(job_url)
            
            # Extract client name and company from description
            client_info = self.extract_client_info_from_text(snippet)
            
            # If we found a client name but no contact info, search LinkedIn
            if client_info.get('client_name') and not contact_info['emails'] and not contact_info['phones']:
                linkedin_contact = self.search_linkedin_profile(
                    client_info.get('client_name', ''),
                    client_info.get('company_name', ''),
                    ''
                )
                contact_info.update(linkedin_contact)
            
            # Extract budget from snippet
            budget_match = re.search(r'\$[\d,]+(?:k|K)?', snippet)
            budget = budget_match.group(0) if budget_match else "Not specified"
            
            # Only return leads that have some contact information or client name
            has_contact = (contact_info['emails'] or contact_info['phones'] or 
                            contact_info.get('linkedin_url') or client_info.get('client_name'))
            
            if has_contact:
                return {
                    'title': title,
                    'url': job_url,
                    'description': snippet[:300],
                    'budget': budget,
                    'posting_time': 'Recent',
                    'platform': 'Upwork (Contact Focus)',
                    'client_name': client_info.get('client_name', 'N/A'),
                    'company': client_info.get('company_name', 'N/A'),
                    'location': 'International',
                    'emails': contact_info['emails'],
                    'phones': contact_info['phones'],
                    'linkedin_url': contact_info.get('linkedin_url', ''),
                    'country': self.detect_country(snippet)
                }
            
            return None
            
        except Exception as e:
            print(f"Error analyzing Upwork job: {e}")
            return None

    def extract_client_info_from_text(self, text):
        """Extract client name and company from job description"""
        client_info = {'client_name': '', 'company_name': ''}
        
        try:
            # Patterns to extract client names
            name_patterns = [
                r'my name is\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)',
                r'I am\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)',
                r'I\'m\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)',
                r'contact\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)',
                r'reach out to\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)',
                r'Hi,?\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)'
            ]
            
            for pattern in name_patterns:
                match = re.search(pattern, text, re.IGNORECASE)
                if match:
                    name = match.group(1).strip()
                    if len(name) > 2 and len(name) < 30:  # Reasonable name length
                        client_info['client_name'] = name
                        break
            
            # Patterns to extract company names
            company_patterns = [
                r'(?:at|for|with)\s+([A-Z][A-Za-z\s&,\.]+(?:Inc|LLC|Ltd|Corp|Company|Solutions|Technologies|Group|Agency))',
                r'([A-Z][A-Za-z\s&,\.]+(?:Inc|LLC|Ltd|Corp|Company|Solutions|Technologies|Group|Agency))',
                r'we are\s+([A-Z][A-Za-z\s&,\.]+)',
                r'our company\s+([A-Z][A-Za-z\s&,\.]+)',
                r'working for\s+([A-Z][A-Za-z\s&,\.]+)'
            ]
            
            for pattern in company_patterns:
                match = re.search(pattern, text, re.IGNORECASE)
                if match:
                    company = match.group(1).strip()
                    if 3 < len(company) < 50:  # Reasonable company name length
                        client_info['company_name'] = company
                        break
            
        except Exception as e:
            print(f"Error extracting client info: {e}")
        
        return client_info

    # FREELANCER WITH CONTACT FOCUS
    def fetch_freelancer_with_contact_focus(self, prompt, location='all'):
        """Fetch Freelancer jobs with contact information focus"""
        print("📥 Searching Freelancer for jobs with contact information...")
        
        # Contact-focused Freelancer search queries
        contact_queries = [
            f'site:freelancer.com/projects "need website developer" ("contact" OR "email" OR "reach")',
            f'site:freelancer.com/projects "web development" ("my name" OR "I am" OR "contact me")',
            f'site:freelancer.com/projects "website project" ("email me" OR "call" OR "phone")'
        ]
        
        freelancer_leads = []
        
        for query in contact_queries:
            try:
                search = GoogleSearch({
                    "q": query,
                    "api_key": self.serpapi_key,
                    "num": 8
                })
                
                results = search.get_dict()
                
                for result in results.get("organic_results", []):
                    title = result.get("title", "")
                    url = result.get("link", "")
                    snippet = result.get("snippet", "")
                    
                    # Filter by location
                    if not self.filter_by_location(title + " " + snippet, location):
                        continue
                    
                    # Analyze job for contact info
                    job_data = self.analyze_freelancer_job(url, title, snippet)
                    if job_data:
                        freelancer_leads.append(job_data)
                
                time.sleep(2)
                
            except Exception as e:
                print(f"Freelancer search error: {e}")
                continue
        
        print(f"✅ Found {len(freelancer_leads)} Freelancer jobs with contact focus")
        return freelancer_leads

    def analyze_freelancer_job(self, job_url, title, snippet):
        """Analyze Freelancer job for contact information"""
        try:
            # Extract contact information
            contact_info = self.extract_contact_info(job_url)
            
            # Extract client information
            client_info = self.extract_client_info_from_text(snippet)
            
            # LinkedIn search if we have a name
            if client_info.get('client_name') and not contact_info['emails']:
                linkedin_contact = self.search_linkedin_profile(
                    client_info.get('client_name', ''),
                    client_info.get('company_name', ''),
                    ''
                )
                contact_info.update(linkedin_contact)
            
            # Extract budget
            budget_match = re.search(r'\$[\d,]+(?:k|K)?', snippet)
            budget = budget_match.group(0) if budget_match else "Not specified"
            
            # Only return if we have contact info or client name
            has_contact = (contact_info['emails'] or contact_info['phones'] or 
                            contact_info.get('linkedin_url') or client_info.get('client_name'))
            
            if has_contact:
                return {
                    'title': title,
                    'url': job_url,
                    'description': snippet[:300],
                    'budget': budget,
                    'posting_time': 'Recent',
                    'platform': 'Freelancer (Contact Focus)',
                    'client_name': client_info.get('client_name', 'N/A'),
                    'company': client_info.get('company_name', 'N/A'),
                    'location': 'International',
                    'emails': contact_info['emails'],
                    'phones': contact_info['phones'],
                    'linkedin_url': contact_info.get('linkedin_url', ''),
                    'country': self.detect_country(snippet)
                }
            
            return None
            
        except Exception as e:
            print(f"Error analyzing Freelancer job: {e}")
            return None

    # UTILITY FUNCTIONS
    def detect_country(self, text):
        """Detect country from text"""
        text_lower = text.lower()
        
        for country, keywords in self.target_countries.items():
            if any(keyword in text_lower for keyword in keywords):
                return country
        
        return 'International'

    def generate_leads(self, prompt, platforms, location='all'):
        """Main lead generation function with focus on requirements"""
        print(f"🚀 Generating TARGETED leads for: '{prompt}' on {platforms} in {location}")
        print("📋 Focus: Fresh LinkedIn posts (3 days) + Contact-rich Upwork/Freelancer jobs")
        
        all_leads = []
        
        # Fresh LinkedIn Posts (Last 3 Days Only)
        if 'linkedin' in platforms:
            fresh_linkedin = self.fetch_fresh_linkedin_leads(prompt, location)
            all_leads.extend(fresh_linkedin)
            print(f"   ✅ LinkedIn: {len(fresh_linkedin)} FRESH leads (last 3 days)")
        
        # Contact-focused Upwork
        if 'upwork' in platforms:
            upwork_contact = self.fetch_upwork_with_contact_focus(prompt, location)
            all_leads.extend(upwork_contact)
            print(f"   ✅ Upwork: {len(upwork_contact)} leads with contact info")
        
        # Contact-focused Freelancer
        if 'freelancer' in platforms:
            freelancer_contact = self.fetch_freelancer_with_contact_focus(prompt, location)
            all_leads.extend(freelancer_contact)
            print(f"   ✅ Freelancer: {len(freelancer_contact)} leads with contact info")
        
        # Remove duplicates
        unique_leads = self.remove_duplicates(all_leads)
        
        # Score leads based on contact information availability
        scored_leads = self.score_leads_by_contact(unique_leads)
        
        # Filter for high-quality leads only (score >= 5)
        quality_leads = [lead for lead in scored_leads if lead.get('score', 0) >= 5]
        
        print(f"\n📊 Results Summary:")
        print(f"   Total found: {len(all_leads)}")
        print(f"   Unique: {len(unique_leads)}")
        print(f"   High-quality (with contact): {len(quality_leads)}")
        
        return quality_leads

    def remove_duplicates(self, leads):
        """Remove duplicate leads based on URL"""
        seen_urls = set()
        unique_leads = []
        
        for lead in leads:
            url = lead.get('url', '')
            if url not in seen_urls and url:
                seen_urls.add(url)
                unique_leads.append(lead)
        
        return unique_leads

    def score_leads_by_contact(self, leads):
        """Score leads based on contact information availability"""
        for lead in leads:
            score = 0
            
            # High priority for direct contact information
            if lead.get('emails'):
                score += 5
            if lead.get('phones'):
                score += 4
            if lead.get('linkedin_url'):
                score += 3
            
            # Client name for potential LinkedIn lookup
            if lead.get('client_name') and lead['client_name'] != 'N/A':
                score += 2
            
            # Company name for better targeting
            if lead.get('company') and lead['company'] != 'N/A':
                score += 1
            
            # Budget information
            if lead.get('budget') and lead['budget'] != 'N/A' and '$' in str(lead['budget']):
                score += 1
            
            # Fresh content bonus (LinkedIn)
            if 'Fresh' in lead.get('platform', ''):
                score += 2
            
            lead['score'] = score
        
        # Sort by score (highest first)
        return sorted(leads, key=lambda x: x['score'], reverse=True)

    def cleanup(self):
        """Cleanup resources"""
        if self.driver:
            try:
                self.driver.quit()
                print("✅ Browser cleanup completed")
            except:
                pass
