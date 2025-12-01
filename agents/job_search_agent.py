"""
Job Search Agent: Parallel job searching across multiple job sites
Uses custom tools for web scraping and API integration
"""

import asyncio
from concurrent.futures import ThreadPoolExecutor
from typing import List, Dict
import logging

# Import job site scrapers (custom tools)
from tools.linkedin_scraper import LinkedInScraper
from tools.indeed_scraper import IndeedScraper
from tools.glassdoor_scraper import GlassdoorScraper

from utils.logging_config import setup_logging


logger = setup_logging(__name__)


class JobSearchAgent:
    """
    Agent responsible for searching multiple job sites in parallel.
    Implements parallel agent execution for efficiency.
    """
    
    def __init__(self, config: Dict):
        """
        Initialize job search agent with API credentials.
        
        Args:
            config: Configuration dict with API keys
        """
        self.config = config
        
        # Initialize scrapers (custom tools)
        self.scrapers = {
            'linkedin': LinkedInScraper(config.get('linkedin_api_key')),
            'indeed': IndeedScraper(config.get('indeed_api_key')),
            'glassdoor': GlassdoorScraper(config.get('glassdoor_api_key'))
        }
        
        logger.info("Job Search Agent initialized with scrapers: " + 
                   ", ".join(self.scrapers.keys()))
    
    def search_parallel(
        self, 
        roles: List[str],
        locations: List[str],
        experience_level: str = None
    ) -> List[Dict]:
        """
        Search multiple job sites in parallel for maximum efficiency.
        This is the key "parallel agents" implementation.
        
        Args:
            roles: List of job titles to search
            locations: List of locations
            experience_level: Experience level filter
            
        Returns:
            Aggregated list of job listings from all sites
        """
        logger.info(f"Starting parallel search for roles: {roles}, locations: {locations}")
        
        all_jobs = []
        
        # Use ThreadPoolExecutor for parallel execution
        with ThreadPoolExecutor(max_workers=len(self.scrapers)) as executor:
            # Submit all search tasks in parallel
            future_to_site = {}
            
            for site_name, scraper in self.scrapers.items():
                for role in roles:
                    for location in locations:
                        future = executor.submit(
                            self._search_single_site,
                            scraper,
                            site_name,
                            role,
                            location,
                            experience_level
                        )
                        future_to_site[future] = (site_name, role, location)
            
            # Collect results as they complete
            for future in future_to_site:
                site_name, role, location = future_to_site[future]
                try:
                    jobs = future.result(timeout=30)  # 30 second timeout per site
                    logger.info(f"Found {len(jobs)} jobs on {site_name} for {role} in {location}")
                    all_jobs.extend(jobs)
                except Exception as e:
                    logger.error(f"Error searching {site_name} for {role}: {str(e)}")
        
        # Deduplicate based on job URL
        unique_jobs = self._deduplicate_jobs(all_jobs)
        
        logger.info(f"Parallel search completed. Total unique jobs: {len(unique_jobs)}")
        return unique_jobs
    
    def _search_single_site(
        self,
        scraper,
        site_name: str,
        role: str,
        location: str,
        experience_level: str = None
    ) -> List[Dict]:
        """
        Search a single job site (executed in parallel).
        
        Args:
            scraper: Scraper instance for the job site
            site_name: Name of the job site
            role: Job title to search
            location: Location filter
            experience_level: Experience level filter
            
        Returns:
            List of job listings from this site
        """
        try:
            jobs = scraper.search(
                keyword=role,
                location=location,
                experience_level=experience_level
            )
            
            # Normalize job data format
            normalized_jobs = []
            for job in jobs:
                normalized_jobs.append({
                    'job_title': job.get('title', ''),
                    'company': job.get('company', ''),
                    'location': job.get('location', location),
                    'job_site': site_name,
                    'job_url': job.get('url', ''),
                    'description': job.get('description', ''),
                    'posted_date': job.get('posted_date', ''),
                    'salary_range': job.get('salary', ''),
                    'employment_type': job.get('employment_type', ''),
                    'experience_level': job.get('experience_level', experience_level),
                    'raw_data': job  # Keep original data for reference
                })
            
            return normalized_jobs
            
        except Exception as e:
            logger.error(f"Error in _search_single_site for {site_name}: {str(e)}")
            return []
    
    def _deduplicate_jobs(self, jobs: List[Dict]) -> List[Dict]:
        """
        Remove duplicate job listings based on URL and company+title.
        
        Args:
            jobs: List of all job listings
            
        Returns:
            Deduplicated list
        """
        seen_urls = set()
        seen_company_title = set()
        unique_jobs = []
        
        for job in jobs:
            url = job.get('job_url', '')
            company_title = f"{job.get('company', '').lower()}_{job.get('job_title', '').lower()}"
            
            # Skip if we've seen this URL
            if url and url in seen_urls:
                continue
            
            # Skip if we've seen this company+title combination
            if company_title in seen_company_title:
                continue
            
            # Add to unique list
            unique_jobs.append(job)
            if url:
                seen_urls.add(url)
            seen_company_title.add(company_title)
        
        logger.info(f"Deduplicated {len(jobs)} jobs to {len(unique_jobs)} unique listings")
        return unique_jobs
    
    def search_single(
        self,
        site: str,
        role: str,
        location: str
    ) -> List[Dict]:
        """
        Search a single job site (non-parallel version).
        Useful for testing or targeted searches.
        
        Args:
            site: Job site name ('linkedin', 'indeed', 'glassdoor')
            role: Job title
            location: Location filter
            
        Returns:
            List of job listings
        """
        if site not in self.scrapers:
            logger.error(f"Unknown job site: {site}")
            return []
        
        scraper = self.scrapers[site]
        return self._search_single_site(scraper, site, role, location)
