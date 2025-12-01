"""
Memory Bank: SQLite database for tracking job applications
Implements long-term memory for deduplication and history tracking
"""

import sqlite3
from datetime import datetime, timedelta
from typing import List, Dict, Optional
from pathlib import Path
import json


class MemoryBank:
    """
    Persistent storage for job application history.
    Implements deduplication rules and state management.
    """
    
    def __init__(self, db_path: str = "data/applications.db"):
        """Initialize database connection and create tables if needed"""
        self.db_path = db_path
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self._init_database()
    
    def _init_database(self):
        """Create tables if they don't exist"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Applications table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS applications (
                id TEXT PRIMARY KEY,
                job_title TEXT NOT NULL,
                company TEXT NOT NULL,
                job_site TEXT NOT NULL,
                job_url TEXT NOT NULL,
                job_description TEXT,
                applied_date TIMESTAMP NOT NULL,
                resume_version TEXT,
                cover_letter_path TEXT,
                status TEXT DEFAULT 'submitted',
                last_check_date TIMESTAMP,
                metadata TEXT
            )
        """)
        
        # Index for fast lookups
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_company_date 
            ON applications(company, applied_date)
        """)
        
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_job_site 
            ON applications(job_site, job_url)
        """)
        
        conn.commit()
        conn.close()
    
    def add_application(self, application: Dict) -> bool:
        """
        Add a new application to the database.
        
        Args:
            application: Dict with job details
            
        Returns:
            True if added successfully, False if duplicate
        """
        # Check for duplicates before adding
        if not self.should_apply(application):
            return False
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            cursor.execute("""
                INSERT INTO applications (
                    id, job_title, company, job_site, job_url,
                    job_description, applied_date, resume_version,
                    cover_letter_path, status, last_check_date, metadata
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                application.get('id'),
                application.get('job_title'),
                application.get('company'),
                application.get('job_site'),
                application.get('job_url'),
                application.get('job_description'),
                application.get('applied_date', datetime.now().isoformat()),
                application.get('resume_version'),
                application.get('cover_letter_path'),
                application.get('status', 'submitted'),
                application.get('last_check_date'),
                json.dumps(application.get('metadata', {}))
            ))
            
            conn.commit()
            return True
            
        except sqlite3.IntegrityError:
            # Duplicate primary key
            return False
        finally:
            conn.close()
    
    def should_apply(self, new_job: Dict, cooldown_days: int = 30) -> bool:
        """
        Determine if application should proceed based on deduplication rules.
        
        Rules:
        1. Exact match (same company + same role) = Skip
        2. Same company + different role + < cooldown_days = Skip
        3. Same company + different role + > cooldown_days = Allow
        4. Same job URL on any site = Skip (duplicate listing)
        
        Args:
            new_job: Job details to check
            cooldown_days: Days to wait before reapplying to same company
            
        Returns:
            True if should apply, False otherwise
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        company = new_job.get('company', '').strip().lower()
        job_title = new_job.get('job_title', '').strip().lower()
        job_url = new_job.get('job_url', '')
        
        # Rule 1 & 2: Check for same company applications
        cutoff_date = (datetime.now() - timedelta(days=cooldown_days)).isoformat()
        
        cursor.execute("""
            SELECT job_title, applied_date 
            FROM applications 
            WHERE LOWER(company) = ? 
            AND applied_date > ?
            ORDER BY applied_date DESC
        """, (company, cutoff_date))
        
        recent_applications = cursor.fetchall()
        
        for past_title, past_date in recent_applications:
            # Exact match - definitely skip
            if past_title.lower() == job_title:
                conn.close()
                return False
            
            # Different role but within cooldown period - skip
            # (Already filtered by cutoff_date in query)
            conn.close()
            return False
        
        # Rule 4: Check for duplicate URL across all job sites
        cursor.execute("""
            SELECT id FROM applications WHERE job_url = ?
        """, (job_url,))
        
        if cursor.fetchone():
            conn.close()
            return False
        
        conn.close()
        return True
    
    def get_application_history(
        self, 
        days: int = 30, 
        company: Optional[str] = None,
        status: Optional[str] = None
    ) -> List[Dict]:
        """
        Retrieve application history with optional filters.
        
        Args:
            days: Number of days to look back
            company: Filter by company name
            status: Filter by application status
            
        Returns:
            List of application records
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cutoff_date = (datetime.now() - timedelta(days=days)).isoformat()
        
        query = "SELECT * FROM applications WHERE applied_date > ?"
        params = [cutoff_date]
        
        if company:
            query += " AND LOWER(company) = ?"
            params.append(company.lower())
        
        if status:
            query += " AND status = ?"
            params.append(status)
        
        query += " ORDER BY applied_date DESC"
        
        cursor.execute(query, params)
        
        columns = [desc[0] for desc in cursor.description]
        results = []
        
        for row in cursor.fetchall():
            record = dict(zip(columns, row))
            # Parse metadata JSON
            if record.get('metadata'):
                record['metadata'] = json.loads(record['metadata'])
            results.append(record)
        
        conn.close()
        return results
    
    def get_statistics(self) -> Dict:
        """Get application statistics for observability"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Total applications
        cursor.execute("SELECT COUNT(*) FROM applications")
        total = cursor.fetchone()[0]
        
        # Applications by status
        cursor.execute("""
            SELECT status, COUNT(*) 
            FROM applications 
            GROUP BY status
        """)
        by_status = dict(cursor.fetchall())
        
        # Applications last 7 days
        seven_days_ago = (datetime.now() - timedelta(days=7)).isoformat()
        cursor.execute("""
            SELECT COUNT(*) 
            FROM applications 
            WHERE applied_date > ?
        """, (seven_days_ago,))
        last_7_days = cursor.fetchone()[0]
        
        # Top companies
        cursor.execute("""
            SELECT company, COUNT(*) as count
            FROM applications
            GROUP BY company
            ORDER BY count DESC
            LIMIT 10
        """)
        top_companies = cursor.fetchall()
        
        conn.close()
        
        return {
            'total_applications': total,
            'by_status': by_status,
            'last_7_days': last_7_days,
            'top_companies': top_companies
        }
    
    def update_application_status(
        self, 
        application_id: str, 
        new_status: str,
        metadata: Optional[Dict] = None
    ) -> bool:
        """Update the status of an application"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        update_data = {
            'status': new_status,
            'last_check_date': datetime.now().isoformat()
        }
        
        if metadata:
            cursor.execute(
                "SELECT metadata FROM applications WHERE id = ?",
                (application_id,)
            )
            result = cursor.fetchone()
            if result and result[0]:
                existing_meta = json.loads(result[0])
                existing_meta.update(metadata)
                update_data['metadata'] = json.dumps(existing_meta)
        
        cursor.execute("""
            UPDATE applications 
            SET status = ?, last_check_date = ?
            WHERE id = ?
        """, (update_data['status'], update_data['last_check_date'], application_id))
        
        conn.commit()
        success = cursor.rowcount > 0
        conn.close()
        
        return success
