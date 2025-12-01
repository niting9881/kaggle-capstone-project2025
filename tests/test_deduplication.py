"""
Unit tests for deduplication logic
"""

import unittest
from datetime import datetime, timedelta
import os
import sys

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from memory.memory_bank import MemoryBank


class TestDeduplication(unittest.TestCase):
    """Test deduplication rules in MemoryBank"""
    
    def setUp(self):
        """Set up test database"""
        self.test_db = 'test_applications.db'
        self.memory_bank = MemoryBank(self.test_db)
        
        # Clear test database
        import sqlite3
        conn = sqlite3.connect(self.test_db)
        conn.execute("DELETE FROM applications")
        conn.commit()
        conn.close()
    
    def tearDown(self):
        """Clean up test database"""
        if os.path.exists(self.test_db):
            os.remove(self.test_db)
    
    def test_first_application_allowed(self):
        """First application to a company should be allowed"""
        job = {
            'id': 'test-1',
            'job_title': 'Data Engineer',
            'company': 'Google',
            'job_site': 'LinkedIn',
            'job_url': 'https://linkedin.com/jobs/123'
        }
        
        result = self.memory_bank.should_apply(job)
        self.assertTrue(result, "First application should be allowed")
    
    def test_exact_duplicate_blocked(self):
        """Exact duplicate (same company + same role) should be blocked"""
        job = {
            'id': 'test-2',
            'job_title': 'Data Engineer',
            'company': 'Google',
            'job_site': 'LinkedIn',
            'job_url': 'https://linkedin.com/jobs/123',
            'applied_date': datetime.now().isoformat()
        }
        
        # Add first application
        self.memory_bank.add_application(job)
        
        # Try to apply again
        job['id'] = 'test-3'  # Different ID
        job['job_url'] = 'https://indeed.com/jobs/456'  # Different URL
        result = self.memory_bank.should_apply(job, cooldown_days=30)
        
        self.assertFalse(result, "Exact duplicate should be blocked")
    
    def test_cooldown_period_enforced(self):
        """Applications within cooldown period should be blocked"""
        # Apply to Google
        job1 = {
            'id': 'test-4',
            'job_title': 'Data Engineer',
            'company': 'Google',
            'job_site': 'LinkedIn',
            'job_url': 'https://linkedin.com/jobs/123',
            'applied_date': datetime.now().isoformat()
        }
        self.memory_bank.add_application(job1)
        
        # Try different role at Google within 30 days
        job2 = {
            'id': 'test-5',
            'job_title': 'Machine Learning Engineer',  # Different role
            'company': 'Google',
            'job_site': 'Indeed',
            'job_url': 'https://indeed.com/jobs/456'
        }
        
        result = self.memory_bank.should_apply(job2, cooldown_days=30)
        self.assertFalse(result, "Application within cooldown should be blocked")
    
    def test_after_cooldown_allowed(self):
        """Applications after cooldown period should be allowed"""
        # Add old application (35 days ago)
        old_date = (datetime.now() - timedelta(days=35)).isoformat()
        job1 = {
            'id': 'test-6',
            'job_title': 'Data Engineer',
            'company': 'Google',
            'job_site': 'LinkedIn',
            'job_url': 'https://linkedin.com/jobs/123',
            'applied_date': old_date
        }
        self.memory_bank.add_application(job1)
        
        # Try different role after cooldown
        job2 = {
            'id': 'test-7',
            'job_title': 'Machine Learning Engineer',
            'company': 'Google',
            'job_site': 'Indeed',
            'job_url': 'https://indeed.com/jobs/456'
        }
        
        result = self.memory_bank.should_apply(job2, cooldown_days=30)
        self.assertTrue(result, "Application after cooldown should be allowed")
    
    def test_duplicate_url_blocked(self):
        """Same job URL on different site should be blocked"""
        job1 = {
            'id': 'test-8',
            'job_title': 'Data Engineer',
            'company': 'Facebook',
            'job_site': 'LinkedIn',
            'job_url': 'https://careers.facebook.com/job/123',
            'applied_date': datetime.now().isoformat()
        }
        self.memory_bank.add_application(job1)
        
        # Same URL but different site (duplicate listing)
        job2 = {
            'id': 'test-9',
            'job_title': 'Data Engineer',
            'company': 'Meta',  # Same company, different name
            'job_site': 'Indeed',
            'job_url': 'https://careers.facebook.com/job/123'  # Same URL
        }
        
        result = self.memory_bank.should_apply(job2)
        self.assertFalse(result, "Duplicate URL should be blocked")
    
    def test_different_company_allowed(self):
        """Applications to different companies should be allowed"""
        job1 = {
            'id': 'test-10',
            'job_title': 'Data Engineer',
            'company': 'Google',
            'job_site': 'LinkedIn',
            'job_url': 'https://linkedin.com/jobs/123',
            'applied_date': datetime.now().isoformat()
        }
        self.memory_bank.add_application(job1)
        
        job2 = {
            'id': 'test-11',
            'job_title': 'Data Engineer',
            'company': 'Amazon',  # Different company
            'job_site': 'LinkedIn',
            'job_url': 'https://linkedin.com/jobs/456'
        }
        
        result = self.memory_bank.should_apply(job2)
        self.assertTrue(result, "Different company should be allowed")


if __name__ == '__main__':
    unittest.main()
