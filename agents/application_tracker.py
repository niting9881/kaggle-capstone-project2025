"""
Application Tracker Agent: Manages application history and deduplication
Implements state management and session tracking
"""

from typing import Dict, List, Optional
import logging

from memory.memory_bank import MemoryBank
from utils.logging_config import setup_logging


logger = setup_logging(__name__)


class ApplicationTrackerAgent:
    """
    Agent responsible for tracking applications and enforcing deduplication rules.
    Implements sessions & state management.
    """
    
    def __init__(self, memory_bank: MemoryBank, config: Dict):
        """
        Initialize tracker with memory bank reference.
        
        Args:
            memory_bank: Shared memory bank instance
            config: Configuration with cooldown days, etc.
        """
        self.memory_bank = memory_bank
        self.config = config
        self.cooldown_days = config.get('cooldown_days', 30)
        
        logger.info(f"Application Tracker initialized with {self.cooldown_days}-day cooldown")
    
    def should_apply(self, job: Dict) -> bool:
        """
        Check if application should proceed based on deduplication rules.
        
        Rules enforced:
        1. No duplicate applications to same company + same role
        2. No applications to same company within cooldown_days
        3. No duplicate job URLs across different sites
        
        Args:
            job: Job listing details
            
        Returns:
            True if should apply, False if duplicate or in cooldown
        """
        # Delegate to memory bank's deduplication logic
        should_proceed = self.memory_bank.should_apply(job, self.cooldown_days)
        
        if not should_proceed:
            logger.info(
                f"Application blocked: {job['job_title']} at {job['company']} "
                f"(duplicate or within {self.cooldown_days}-day cooldown)"
            )
        
        return should_proceed
    
    def track_application(self, application: Dict) -> bool:
        """
        Record a new application in the memory bank.
        
        Args:
            application: Application details to track
            
        Returns:
            True if tracked successfully
        """
        success = self.memory_bank.add_application(application)
        
        if success:
            logger.info(
                f"Tracked application: {application['job_title']} at {application['company']} "
                f"on {application['job_site']}"
            )
        else:
            logger.error(f"Failed to track application: {application['id']}")
        
        return success
    
    def get_recent_applications(self, days: int = 7) -> List[Dict]:
        """
        Get recent application history.
        
        Args:
            days: Number of days to look back
            
        Returns:
            List of recent applications
        """
        applications = self.memory_bank.get_application_history(days=days)
        logger.info(f"Retrieved {len(applications)} applications from last {days} days")
        return applications
    
    def get_company_history(self, company: str) -> List[Dict]:
        """
        Get all applications to a specific company.
        
        Args:
            company: Company name
            
        Returns:
            List of applications to this company
        """
        applications = self.memory_bank.get_application_history(
            days=365,  # Look back 1 year
            company=company
        )
        logger.info(f"Found {len(applications)} applications to {company}")
        return applications
    
    def update_status(
        self, 
        application_id: str, 
        new_status: str,
        metadata: Optional[Dict] = None
    ) -> bool:
        """
        Update application status (e.g., 'submitted' -> 'interview_scheduled').
        
        Args:
            application_id: Unique application ID
            new_status: New status value
            metadata: Additional metadata to store
            
        Returns:
            True if updated successfully
        """
        success = self.memory_bank.update_application_status(
            application_id, 
            new_status,
            metadata
        )
        
        if success:
            logger.info(f"Updated application {application_id} status to {new_status}")
        
        return success
    
    def get_statistics(self) -> Dict:
        """
        Get application statistics for observability.
        
        Returns:
            Statistics dictionary
        """
        stats = self.memory_bank.get_statistics()
        logger.debug(f"Application statistics: {stats}")
        return stats
