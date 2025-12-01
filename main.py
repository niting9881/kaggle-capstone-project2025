"""
Main Entry Point for AI-Powered Job Application Agent
Kaggle Agentic AI Capstone Project 2025
"""

import os
import argparse
from datetime import datetime
from dotenv import load_dotenv

from agents.orchestrator import OrchestratorAgent
from utils.logging_config import setup_logging


# Load environment variables
load_dotenv()

logger = setup_logging(__name__)


def load_config() -> dict:
    """Load configuration from environment variables"""
    return {
        # API Keys
        'google_api_key': os.getenv('GOOGLE_API_KEY'),
        'linkedin_api_key': os.getenv('LINKEDIN_API_KEY'),
        'indeed_api_key': os.getenv('INDEED_API_KEY'),
        'glassdoor_api_key': os.getenv('GLASSDOOR_API_KEY'),
        
        # Email Configuration
        'smtp_host': os.getenv('SMTP_HOST', 'smtp.gmail.com'),
        'smtp_port': int(os.getenv('SMTP_PORT', 587)),
        'smtp_user': os.getenv('SMTP_USER'),
        'smtp_password': os.getenv('SMTP_PASSWORD'),
        'notification_email': os.getenv('NOTIFICATION_EMAIL'),
        
        # Job Search Configuration
        'target_roles': os.getenv('TARGET_ROLES', 'Data Engineer').split(','),
        'target_locations': os.getenv('TARGET_LOCATIONS', 'Remote').split(','),
        'experience_level': os.getenv('EXPERIENCE_LEVEL', 'Mid-Senior level'),
        
        # Application Settings
        'cooldown_days': int(os.getenv('COOLDOWN_DAYS', 30)),
        'max_applications_per_day': int(os.getenv('MAX_APPLICATIONS_PER_DAY', 10)),
        
        # Database
        'database_url': os.getenv('DATABASE_URL', 'data/applications.db'),
        
        # Resume Template
        'resume_template_path': 'data/resume_template.json'
    }


def run_once(config: dict, role: str = None):
    """
    Run job application workflow once (manual mode).
    
    Args:
        config: Configuration dictionary
        role: Specific role to search for (overrides config)
    """
    logger.info("=" * 60)
    logger.info("Starting AI Job Application Agent - Manual Mode")
    logger.info("=" * 60)
    
    # Override role if specified
    if role:
        target_roles = [role]
    else:
        target_roles = config['target_roles']
    
    target_locations = config['target_locations']
    max_applications = config['max_applications_per_day']
    
    logger.info(f"Target roles: {target_roles}")
    logger.info(f"Target locations: {target_locations}")
    logger.info(f"Max applications: {max_applications}")
    
    # Initialize orchestrator
    orchestrator = OrchestratorAgent(config)
    
    # Run workflow
    result = orchestrator.run(
        target_roles=target_roles,
        target_locations=target_locations,
        max_applications=max_applications
    )
    
    # Display results
    logger.info("=" * 60)
    logger.info("Workflow Completed")
    logger.info("=" * 60)
    logger.info(f"Success: {result['success']}")
    logger.info(f"Session ID: {result['session_id']}")
    logger.info(f"Jobs Found: {result.get('jobs_found', 0)}")
    logger.info(f"Applications Submitted: {result.get('applications_submitted', 0)}")
    logger.info(f"Applications Skipped: {result.get('applications_skipped', 0)}")
    
    # Show statistics
    stats = orchestrator.get_statistics()
    logger.info(f"\nTotal Applications (All Time): {stats['total_applications']}")
    logger.info(f"Applications Last 7 Days: {stats['last_7_days']}")


def run_scheduled(config: dict, schedule: str):
    """
    Run job application workflow on a schedule (long-running mode).
    Implements pause/resume capabilities for scheduled execution.
    
    Args:
        config: Configuration dictionary
        schedule: Cron schedule string (e.g., "0 9 * * *" for daily at 9 AM)
    """
    import schedule as sched
    import time
    
    logger.info("=" * 60)
    logger.info("Starting AI Job Application Agent - Scheduled Mode")
    logger.info(f"Schedule: {schedule}")
    logger.info("=" * 60)
    
    def job():
        """Job to run on schedule"""
        logger.info(f"\n{'='*60}")
        logger.info(f"Scheduled run triggered at {datetime.now()}")
        logger.info(f"{'='*60}\n")
        run_once(config)
    
    # Parse cron schedule (simplified - supports "0 9 * * *" format)
    parts = schedule.split()
    if len(parts) == 5:
        minute, hour = parts[0], parts[1]
        schedule_time = f"{hour}:{minute}"
        logger.info(f"Scheduling daily run at {schedule_time}")
        sched.every().day.at(schedule_time).do(job)
    else:
        logger.error(f"Invalid schedule format: {schedule}")
        return
    
    # Run immediately on startup
    logger.info("Running initial job...")
    job()
    
    # Keep running
    logger.info("\nAgent is now running on schedule. Press Ctrl+C to stop.")
    try:
        while True:
            sched.run_pending()
            time.sleep(60)  # Check every minute
    except KeyboardInterrupt:
        logger.info("\nScheduled agent stopped by user")


def show_history(config: dict, days: int = 30):
    """
    Display application history.
    
    Args:
        config: Configuration dictionary
        days: Number of days to look back
    """
    from memory.memory_bank import MemoryBank
    
    logger.info(f"Application History (Last {days} days)")
    logger.info("=" * 60)
    
    memory_bank = MemoryBank(config['database_url'])
    applications = memory_bank.get_application_history(days=days)
    
    if not applications:
        logger.info("No applications found.")
        return
    
    for app in applications:
        logger.info(f"\n{app['applied_date']}")
        logger.info(f"  Company: {app['company']}")
        logger.info(f"  Role: {app['job_title']}")
        logger.info(f"  Site: {app['job_site']}")
        logger.info(f"  Status: {app['status']}")
        logger.info(f"  URL: {app['job_url']}")
    
    # Show statistics
    stats = memory_bank.get_statistics()
    logger.info("\n" + "=" * 60)
    logger.info("Statistics")
    logger.info("=" * 60)
    logger.info(f"Total Applications: {stats['total_applications']}")
    logger.info(f"Last 7 Days: {stats['last_7_days']}")
    logger.info(f"\nApplications by Status:")
    for status, count in stats['by_status'].items():
        logger.info(f"  {status}: {count}")
    logger.info(f"\nTop Companies:")
    for company, count in stats['top_companies']:
        logger.info(f"  {company}: {count} applications")


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(
        description='AI-Powered Job Application Agent',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Run once for Data Engineer role
  python main.py --mode once --role "Data Engineer"
  
  # Run on schedule (daily at 9 AM)
  python main.py --mode scheduled --schedule "0 9 * * *"
  
  # View application history
  python main.py --history --days 30
        """
    )
    
    parser.add_argument(
        '--mode',
        choices=['once', 'scheduled'],
        help='Execution mode: run once or on schedule'
    )
    
    parser.add_argument(
        '--role',
        help='Specific job role to search for (overrides config)'
    )
    
    parser.add_argument(
        '--schedule',
        default='0 9 * * *',
        help='Cron schedule for scheduled mode (default: 0 9 * * * = daily at 9 AM)'
    )
    
    parser.add_argument(
        '--history',
        action='store_true',
        help='Show application history'
    )
    
    parser.add_argument(
        '--days',
        type=int,
        default=30,
        help='Number of days to look back for history (default: 30)'
    )
    
    args = parser.parse_args()
    
    # Load configuration
    config = load_config()
    
    # Validate configuration
    if not config['google_api_key']:
        logger.error("GOOGLE_API_KEY not set in environment variables!")
        return
    
    # Execute based on arguments
    if args.history:
        show_history(config, args.days)
    elif args.mode == 'once':
        run_once(config, args.role)
    elif args.mode == 'scheduled':
        run_scheduled(config, args.schedule)
    else:
        parser.print_help()


if __name__ == '__main__':
    main()
