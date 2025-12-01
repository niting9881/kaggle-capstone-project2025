"""
Orchestrator Agent: Main coordinator for the job application workflow
Implements sequential agent coordination and long-running operations (pause/resume)
"""

import os
import uuid
from datetime import datetime
from typing import List, Dict, Optional
import logging

# Import sub-agents
from agents.job_search_agent import JobSearchAgent
from agents.resume_customizer import ResumeCustomizerAgent
from agents.application_tracker import ApplicationTrackerAgent
from agents.email_notifier import EmailNotifierAgent

# Import memory and utilities
from memory.memory_bank import MemoryBank
from utils.logging_config import setup_logging


logger = setup_logging(__name__)


class OrchestratorAgent:
    """
    Main orchestrator that coordinates all sub-agents.
    Implements sequential workflow with pause/resume capabilities.
    """
    
    def __init__(self, config: Dict):
        """
        Initialize orchestrator with configuration.
        
        Args:
            config: Configuration dict with API keys, settings, etc.
        """
        self.config = config
        self.memory_bank = MemoryBank(config.get('database_url', 'data/applications.db'))
        
        # Initialize sub-agents
        self.job_search_agent = JobSearchAgent(config)
        self.resume_customizer = ResumeCustomizerAgent(config)
        self.application_tracker = ApplicationTrackerAgent(self.memory_bank, config)
        self.email_notifier = EmailNotifierAgent(config)
        
        # State for pause/resume
        self.state = {
            'session_id': str(uuid.uuid4()),
            'started_at': datetime.now().isoformat(),
            'status': 'initialized',
            'jobs_processed': 0,
            'applications_submitted': 0,
            'applications_skipped': 0
        }
        
        logger.info(f"Orchestrator initialized with session {self.state['session_id']}")
    
    def run(
        self, 
        target_roles: List[str],
        target_locations: List[str],
        max_applications: int = 10
    ) -> Dict:
        """
        Main workflow execution.
        
        Args:
            target_roles: List of job titles to search for
            target_locations: List of locations
            max_applications: Maximum applications to submit per run
            
        Returns:
            Summary of execution results
        """
        logger.info(f"Starting job application workflow for roles: {target_roles}")
        self.state['status'] = 'running'
        
        try:
            # Step 1: Search for jobs (parallel across multiple sites)
            logger.info("Step 1: Searching job sites...")
            job_listings = self.job_search_agent.search_parallel(
                roles=target_roles,
                locations=target_locations
            )
            logger.info(f"Found {len(job_listings)} job listings")
            
            # Step 2: Filter and process each job
            applications_submitted = []
            applications_skipped = []
            
            for job in job_listings:
                self.state['jobs_processed'] += 1
                
                # Check if we've reached the daily limit
                if len(applications_submitted) >= max_applications:
                    logger.info(f"Reached maximum applications limit ({max_applications})")
                    break
                
                # Step 3: Check if we should apply (deduplication)
                logger.info(f"Checking application eligibility for: {job['job_title']} at {job['company']}")
                should_apply = self.application_tracker.should_apply(job)
                
                if not should_apply:
                    logger.info(f"Skipping: {job['job_title']} at {job['company']} (duplicate or cooldown)")
                    applications_skipped.append({
                        'job': job,
                        'reason': 'duplicate_or_cooldown'
                    })
                    self.state['applications_skipped'] += 1
                    continue
                
                # Step 4: Customize resume for this specific job
                logger.info(f"Customizing resume for: {job['job_title']} at {job['company']}")
                customized_materials = self.resume_customizer.customize(job)
                
                # Step 5: Submit application (in real implementation, this would actually submit)
                logger.info(f"Submitting application to: {job['company']}")
                application_result = self._submit_application(job, customized_materials)
                
                # Step 6: Track the application in memory bank
                application_record = {
                    'id': str(uuid.uuid4()),
                    'job_title': job['job_title'],
                    'company': job['company'],
                    'job_site': job['job_site'],
                    'job_url': job['job_url'],
                    'job_description': job.get('description', ''),
                    'applied_date': datetime.now().isoformat(),
                    'resume_version': customized_materials['resume_path'],
                    'cover_letter_path': customized_materials.get('cover_letter_path'),
                    'status': 'submitted',
                    'metadata': {
                        'session_id': self.state['session_id'],
                        'customization_score': customized_materials.get('relevance_score', 0)
                    }
                }
                
                self.application_tracker.track_application(application_record)
                applications_submitted.append(application_record)
                self.state['applications_submitted'] += 1
                
                # Step 7: Send confirmation email
                logger.info(f"Sending confirmation email for: {job['company']}")
                self.email_notifier.send_application_confirmation(application_record)
            
            # Step 8: Send summary email
            logger.info("Sending summary email...")
            self.email_notifier.send_daily_summary({
                'total_jobs_found': len(job_listings),
                'applications_submitted': applications_submitted,
                'applications_skipped': applications_skipped,
                'session_id': self.state['session_id']
            })
            
            # Update final state
            self.state['status'] = 'completed'
            self.state['completed_at'] = datetime.now().isoformat()
            
            logger.info(f"Workflow completed. Submitted {len(applications_submitted)} applications")
            
            return {
                'success': True,
                'session_id': self.state['session_id'],
                'jobs_found': len(job_listings),
                'applications_submitted': len(applications_submitted),
                'applications_skipped': len(applications_skipped),
                'details': {
                    'submitted': applications_submitted,
                    'skipped': applications_skipped
                }
            }
            
        except Exception as e:
            logger.error(f"Error in orchestrator workflow: {str(e)}", exc_info=True)
            self.state['status'] = 'failed'
            self.state['error'] = str(e)
            
            return {
                'success': False,
                'error': str(e),
                'session_id': self.state['session_id']
            }
    
    def _submit_application(self, job: Dict, materials: Dict) -> Dict:
        """
        Submit application to job site (placeholder for actual implementation).
        In production, this would use job site APIs or web automation.
        
        Args:
            job: Job listing details
            materials: Customized resume and cover letter
            
        Returns:
            Submission result
        """
        # This is a placeholder. In real implementation, you would:
        # 1. Navigate to job application page
        # 2. Fill out application form
        # 3. Upload resume and cover letter
        # 4. Submit form
        # 5. Capture confirmation
        
        logger.info(f"[SIMULATION] Application submitted to {job['company']}")
        
        return {
            'submitted': True,
            'submission_time': datetime.now().isoformat(),
            'confirmation_number': f"CONF-{uuid.uuid4().hex[:8].upper()}"
        }
    
    def pause(self) -> Dict:
        """
        Pause execution and save state.
        Enables long-running operations with pause/resume.
        
        Returns:
            Current state for resumption
        """
        logger.info(f"Pausing orchestrator session {self.state['session_id']}")
        self.state['status'] = 'paused'
        self.state['paused_at'] = datetime.now().isoformat()
        
        # In production, save state to persistent storage
        return self.state.copy()
    
    def resume(self, saved_state: Dict) -> None:
        """
        Resume execution from saved state.
        
        Args:
            saved_state: Previously saved state from pause()
        """
        logger.info(f"Resuming orchestrator session {saved_state['session_id']}")
        self.state = saved_state
        self.state['status'] = 'running'
        self.state['resumed_at'] = datetime.now().isoformat()
    
    def get_statistics(self) -> Dict:
        """
        Get execution statistics from memory bank.
        Used for observability and metrics.
        
        Returns:
            Statistics dictionary
        """
        stats = self.memory_bank.get_statistics()
        stats['current_session'] = self.state
        return stats
