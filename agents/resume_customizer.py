"""
Resume Customizer Agent: AI-powered resume and cover letter customization
Uses Gemini LLM to analyze job descriptions and tailor application materials
"""

import json
import os
from typing import Dict
import logging

import google.generativeai as genai

from utils.logging_config import setup_logging


logger = setup_logging(__name__)


class ResumeCustomizerAgent:
    """
    Agent that uses Gemini to customize resumes and cover letters.
    Implements LLM-powered agent for intelligent content generation.
    """
    
    def __init__(self, config: Dict):
        """
        Initialize resume customizer with Gemini API.
        
        Args:
            config: Configuration dict with API keys and resume template
        """
        self.config = config
        
        # Configure Gemini
        genai.configure(api_key=config.get('google_api_key'))
        self.model = genai.GenerativeModel('gemini-1.5-pro')
        
        # Load resume template
        self.resume_template = self._load_resume_template(
            config.get('resume_template_path', 'data/resume_template.json')
        )
        
        logger.info("Resume Customizer Agent initialized with Gemini")
    
    def _load_resume_template(self, template_path: str) -> Dict:
        """Load user's resume template from JSON file"""
        try:
            if os.path.exists(template_path):
                with open(template_path, 'r') as f:
                    return json.load(f)
            else:
                logger.warning(f"Resume template not found at {template_path}")
                return self._get_default_template()
        except Exception as e:
            logger.error(f"Error loading resume template: {str(e)}")
            return self._get_default_template()
    
    def _get_default_template(self) -> Dict:
        """Default resume template structure"""
        return {
            "name": "Your Name",
            "email": "your.email@example.com",
            "phone": "(123) 456-7890",
            "summary": "Professional summary...",
            "skills": ["Python", "SQL", "Machine Learning"],
            "experience": [
                {
                    "title": "Data Engineer",
                    "company": "Company Name",
                    "duration": "2020-Present",
                    "achievements": []
                }
            ],
            "education": []
        }
    
    def customize(self, job: Dict) -> Dict:
        """
        Customize resume and generate cover letter for specific job.
        
        Args:
            job: Job listing details
            
        Returns:
            Dict with paths to customized materials and metadata
        """
        logger.info(f"Customizing resume for: {job['job_title']} at {job['company']}")
        
        # Extract key requirements from job description using Gemini
        key_requirements = self._extract_requirements(job)
        
        # Customize resume sections
        customized_summary = self._customize_summary(job, key_requirements)
        customized_skills = self._customize_skills(job, key_requirements)
        customized_experience = self._customize_experience(job, key_requirements)
        
        # Generate cover letter
        cover_letter = self._generate_cover_letter(job, key_requirements)
        
        # Calculate relevance score (0-100)
        relevance_score = self._calculate_relevance(job, key_requirements)
        
        # Build customized resume
        customized_resume = self.resume_template.copy()
        customized_resume['summary'] = customized_summary
        customized_resume['skills'] = customized_skills
        customized_resume['experience'] = customized_experience
        
        # Save to files (in production, would generate PDF)
        resume_path = self._save_resume(customized_resume, job)
        cover_letter_path = self._save_cover_letter(cover_letter, job)
        
        logger.info(f"Resume customized with relevance score: {relevance_score}")
        
        return {
            'resume_path': resume_path,
            'cover_letter_path': cover_letter_path,
            'relevance_score': relevance_score,
            'key_requirements': key_requirements,
            'customized_sections': {
                'summary': customized_summary,
                'skills': customized_skills,
                'cover_letter': cover_letter
            }
        }
    
    def _extract_requirements(self, job: Dict) -> Dict:
        """
        Use Gemini to extract key requirements from job description.
        
        Args:
            job: Job details with description
            
        Returns:
            Structured requirements
        """
        prompt = f"""
        Analyze this job description and extract key requirements:
        
        Job Title: {job['job_title']}
        Company: {job['company']}
        Description: {job.get('description', '')}
        
        Extract and return a JSON object with:
        1. required_skills: List of must-have technical skills
        2. preferred_skills: List of nice-to-have skills
        3. experience_years: Required years of experience
        4. key_responsibilities: Top 5 responsibilities
        5. company_values: Company culture keywords
        
        Return only valid JSON, no additional text.
        """
        
        try:
            response = self.model.generate_content(prompt)
            requirements = json.loads(response.text)
            logger.debug(f"Extracted requirements: {requirements}")
            return requirements
        except Exception as e:
            logger.error(f"Error extracting requirements: {str(e)}")
            return {
                'required_skills': [],
                'preferred_skills': [],
                'experience_years': 0,
                'key_responsibilities': [],
                'company_values': []
            }
    
    def _customize_summary(self, job: Dict, requirements: Dict) -> str:
        """
        Generate customized professional summary using Gemini.
        
        Args:
            job: Job details
            requirements: Extracted requirements
            
        Returns:
            Customized summary text
        """
        prompt = f"""
        Write a professional summary (3-4 sentences) for a resume targeting this position:
        
        Job Title: {job['job_title']}
        Company: {job['company']}
        Required Skills: {', '.join(requirements.get('required_skills', []))}
        
        Base Resume Summary: {self.resume_template.get('summary', '')}
        
        Tailor the summary to highlight relevant experience and skills for this role.
        Be specific and quantify achievements where possible.
        """
        
        try:
            response = self.model.generate_content(prompt)
            return response.text.strip()
        except Exception as e:
            logger.error(f"Error customizing summary: {str(e)}")
            return self.resume_template.get('summary', '')
    
    def _customize_skills(self, job: Dict, requirements: Dict) -> list:
        """
        Reorder and emphasize relevant skills based on job requirements.
        
        Args:
            job: Job details
            requirements: Extracted requirements
            
        Returns:
            Ordered list of skills
        """
        base_skills = set(self.resume_template.get('skills', []))
        required_skills = set(requirements.get('required_skills', []))
        preferred_skills = set(requirements.get('preferred_skills', []))
        
        # Prioritize skills that match requirements
        matching_skills = list(base_skills & required_skills)
        matching_preferred = list(base_skills & preferred_skills)
        other_skills = list(base_skills - required_skills - preferred_skills)
        
        # Return ordered list: required first, then preferred, then others
        return matching_skills + matching_preferred + other_skills
    
    def _customize_experience(self, job: Dict, requirements: Dict) -> list:
        """
        Reorder and emphasize relevant experience using Gemini.
        
        Args:
            job: Job details
            requirements: Extracted requirements
            
        Returns:
            List of experience entries with emphasized achievements
        """
        # In production, would use Gemini to rewrite achievement bullets
        # For now, return original experience
        return self.resume_template.get('experience', [])
    
    def _generate_cover_letter(self, job: Dict, requirements: Dict) -> str:
        """
        Generate customized cover letter using Gemini.
        
        Args:
            job: Job details
            requirements: Extracted requirements
            
        Returns:
            Cover letter text
        """
        prompt = f"""
        Write a professional cover letter for this job application:
        
        Job Title: {job['job_title']}
        Company: {job['company']}
        Key Requirements: {', '.join(requirements.get('required_skills', []))}
        Key Responsibilities: {', '.join(requirements.get('key_responsibilities', []))}
        
        Applicant Background:
        {json.dumps(self.resume_template.get('experience', []), indent=2)}
        
        Write a compelling 3-paragraph cover letter that:
        1. Expresses enthusiasm for the role and company
        2. Highlights relevant experience and skills
        3. Closes with a call to action
        
        Keep it professional, concise, and tailored to the specific role.
        """
        
        try:
            response = self.model.generate_content(prompt)
            return response.text.strip()
        except Exception as e:
            logger.error(f"Error generating cover letter: {str(e)}")
            return f"Dear Hiring Manager at {job['company']},\n\nI am writing to express my interest in the {job['job_title']} position..."
    
    def _calculate_relevance(self, job: Dict, requirements: Dict) -> int:
        """
        Calculate how well the resume matches the job (0-100 score).
        
        Args:
            job: Job details
            requirements: Extracted requirements
            
        Returns:
            Relevance score (0-100)
        """
        base_skills = set(skill.lower() for skill in self.resume_template.get('skills', []))
        required_skills = set(skill.lower() for skill in requirements.get('required_skills', []))
        
        if not required_skills:
            return 75  # Default if no requirements extracted
        
        # Calculate skill match percentage
        matching_skills = base_skills & required_skills
        match_percentage = (len(matching_skills) / len(required_skills)) * 100
        
        return min(int(match_percentage), 100)
    
    def _save_resume(self, resume: Dict, job: Dict) -> str:
        """
        Save customized resume to file.
        In production, would generate PDF.
        
        Args:
            resume: Customized resume data
            job: Job details for filename
            
        Returns:
            Path to saved resume
        """
        # Create output directory
        os.makedirs('data/customized_resumes', exist_ok=True)
        
        # Generate filename
        safe_company = job['company'].replace(' ', '_').replace('/', '_')
        safe_title = job['job_title'].replace(' ', '_').replace('/', '_')
        filename = f"resume_{safe_company}_{safe_title}.json"
        filepath = os.path.join('data/customized_resumes', filename)
        
        # Save as JSON (in production, would generate PDF)
        with open(filepath, 'w') as f:
            json.dump(resume, f, indent=2)
        
        logger.debug(f"Saved resume to: {filepath}")
        return filepath
    
    def _save_cover_letter(self, cover_letter: str, job: Dict) -> str:
        """
        Save cover letter to file.
        
        Args:
            cover_letter: Cover letter text
            job: Job details for filename
            
        Returns:
            Path to saved cover letter
        """
        os.makedirs('data/cover_letters', exist_ok=True)
        
        safe_company = job['company'].replace(' ', '_').replace('/', '_')
        safe_title = job['job_title'].replace(' ', '_').replace('/', '_')
        filename = f"cover_letter_{safe_company}_{safe_title}.txt"
        filepath = os.path.join('data/cover_letters', filename)
        
        with open(filepath, 'w') as f:
            f.write(cover_letter)
        
        logger.debug(f"Saved cover letter to: {filepath}")
        return filepath
