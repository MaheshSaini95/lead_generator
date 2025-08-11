from fastapi import FastAPI, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List
import asyncio
from concurrent.futures import ThreadPoolExecutor
import logging
from datetime import datetime
from scraper import LeadGenerator

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Targeted Lead Generator", version="2.0")

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Thread pool for parallel processing
executor = ThreadPoolExecutor(max_workers=4)

# Request model
class LeadRequest(BaseModel):
    prompt: str
    platforms: List[str]
    location: str = 'all'

# ✅ SET YOUR CREDENTIALS HERE
PLATFORM_CREDENTIALS = {
     'upwork': {
        'username': 'maheshsaini75318@gmail.com',      # ← Your Upwork email
        'password': 'Muhana@302029#$'               # ← Your Upwork password
    },
    'freelancer': {
        'username': 'maheshsaini75318@gmail.com',   # ← Your Freelancer email
        'password': 'Muhana@302029'           # ← Your Freelancer password
    },
    'fiverr': {
        'username': 'maheshsaini75318@gmail.com',       # ← Your Fiverr email
        'password': 'Muhana@302029'               # ← Your Fiverr password
    }
}

# ✅ SET YOUR SERPAPI KEY HERE
SERPAPI_KEY = "7604dac9e572d1b8357af9061a9f4c6ee6c9bf64c9a1c1d0dfd3eea68a2cc319"  # ← Your SerpAPI key

def run_scraper_safe(scraper_func, prompt, platforms, location):
    """Safely run scraper with error handling"""
    try:
        return scraper_func(prompt, platforms, location)
    except Exception as e:
        logger.error(f"Error in scraper: {e}")
        return []

@app.post("/generate-leads")
async def generate_targeted_leads(request: LeadRequest):
    """Generate targeted leads based on your specific requirements"""
    try:
        logger.info(f"Generating TARGETED leads for: '{request.prompt}'")
        logger.info(f"Platforms: {request.platforms}")
        logger.info(f"Location: {request.location}")
        logger.info(f"Requirements: Fresh LinkedIn (3 days) + Contact-rich jobs")
        
        # Initialize lead generator
        lead_generator = LeadGenerator(PLATFORM_CREDENTIALS, SERPAPI_KEY)
        
        # Run lead generation
        loop = asyncio.get_event_loop()
        leads = await loop.run_in_executor(
            executor,
            run_scraper_safe,
            lead_generator.generate_leads,
            request.prompt,
            request.platforms,
            request.location
        )
        
        # Cleanup resources
        lead_generator.cleanup()
        
        # Separate leads by type for better analysis
        fresh_linkedin = [l for l in leads if 'Fresh' in l.get('platform', '')]
        contact_upwork = [l for l in leads if 'Upwork' in l.get('platform', '')]
        contact_freelancer = [l for l in leads if 'Freelancer' in l.get('platform', '')]
        
        return {
            "status": "success",
            "leads": leads,
            "total_leads": len(leads),
            "breakdown": {
                "fresh_linkedin_posts": len(fresh_linkedin),
                "upwork_with_contact": len(contact_upwork),
                "freelancer_with_contact": len(contact_freelancer)
            },
            "platforms_searched": request.platforms,
            "location_filter": request.location,
            "search_focus": "Fresh LinkedIn posts (last 3 days) + Jobs with contact information",
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
        
    except Exception as e:
        logger.error(f"Error generating targeted leads: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "message": "Targeted Lead Generator API is running",
        "focus": "Fresh LinkedIn posts (3 days) + Contact-rich Upwork/Freelancer jobs",
        "features": [
            "LinkedIn posts from last 3 days only",
            "Upwork jobs with email/phone/client names",
            "Freelancer jobs with contact information",
            "Automatic LinkedIn profile lookup for client names",
            "Contact information extraction and verification"
        ]
    }

@app.get("/countries")
async def get_countries():
    """Get list of target countries"""
    countries = [
        {"value": "all", "label": "All Countries (International only)"},
        {"value": "USA", "label": "🇺🇸 United States"},
        {"value": "UK", "label": "🇬🇧 United Kingdom"},
        {"value": "Canada", "label": "🇨🇦 Canada"},
        {"value": "Australia", "label": "🇦🇺 Australia"},
        {"value": "Germany", "label": "🇩🇪 Germany"},
        {"value": "Netherlands", "label": "🇳🇱 Netherlands"},
        {"value": "France", "label": "🇫🇷 France"},
        {"value": "Switzerland", "label": "🇨🇭 Switzerland"},
        {"value": "UAE", "label": "🇦🇪 UAE"}
    ]
    
    return {"countries": countries}

@app.get("/platforms")
async def get_platforms():
    """Get list of available platforms"""
    platforms = [
        {
            "value": "linkedin", 
            "label": "💼 LinkedIn (Fresh Posts)", 
            "description": "Posts from last 3 days only with contact information"
        },
        {
            "value": "upwork", 
            "label": "💻 Upwork (Contact Focus)", 
            "description": "Jobs with client email/phone/names for LinkedIn lookup"
        },
        {
            "value": "freelancer", 
            "label": "🔧 Freelancer (Contact Focus)", 
            "description": "Projects with client contact information"
        }
    ]
    
    return {"platforms": platforms}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
