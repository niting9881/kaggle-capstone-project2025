"""
Email Notifier Agent: Sends confirmation emails and daily summaries
Uses MCP email tool / SMTP for notifications
"""

import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Dict, List
import logging
from datetime import datetime

from utils.logging_config import setup_logging


logger = setup_logging(__name__)


class EmailNotifierAgent:
    """
    Agent that sends email notifications about application submissions.
    Implements MCP tool integration for email functionality.
    """
    
    def __init__(self, config: Dict):
        """
        Initialize email notifier with SMTP configuration.
        
        Args:
            config: Configuration dict with SMTP settings
        """
        self.config = config
        self.smtp_host = config.get('smtp_host', 'smtp.gmail.com')
        self.smtp_port = config.get('smtp_port', 587)
        self.smtp_user = config.get('smtp_user')
        self.smtp_password = config.get('smtp_password')
        self.notification_email = config.get('notification_email')
        
        logger.info(f"Email Notifier initialized (sending to {self.notification_email})")
    
    def send_application_confirmation(self, application: Dict) -> bool:
        """
        Send confirmation email for a single application submission.
        
        Args:
            application: Application details
            
        Returns:
            True if email sent successfully
        """
        subject = f"✅ Application Submitted: {application['job_title']} at {application['company']}"
        
        body = f"""
        <html>
        <body>
            <h2>Job Application Confirmation</h2>
            
            <p>Your application has been successfully submitted!</p>
            
            <table style="border-collapse: collapse; width: 100%;">
                <tr>
                    <td style="padding: 8px; border: 1px solid #ddd;"><strong>Job Title</strong></td>
                    <td style="padding: 8px; border: 1px solid #ddd;">{application['job_title']}</td>
                </tr>
                <tr>
                    <td style="padding: 8px; border: 1px solid #ddd;"><strong>Company</strong></td>
                    <td style="padding: 8px; border: 1px solid #ddd;">{application['company']}</td>
                </tr>
                <tr>
                    <td style="padding: 8px; border: 1px solid #ddd;"><strong>Job Site</strong></td>
                    <td style="padding: 8px; border: 1px solid #ddd;">{application['job_site']}</td>
                </tr>
                <tr>
                    <td style="padding: 8px; border: 1px solid #ddd;"><strong>Application Date</strong></td>
                    <td style="padding: 8px; border: 1px solid #ddd;">{application['applied_date']}</td>
                </tr>
                <tr>
                    <td style="padding: 8px; border: 1px solid #ddd;"><strong>Job URL</strong></td>
                    <td style="padding: 8px; border: 1px solid #ddd;">
                        <a href="{application['job_url']}">{application['job_url']}</a>
                    </td>
                </tr>
                <tr>
                    <td style="padding: 8px; border: 1px solid #ddd;"><strong>Resume Used</strong></td>
                    <td style="padding: 8px; border: 1px solid #ddd;">{application.get('resume_version', 'N/A')}</td>
                </tr>
            </table>
            
            <p style="margin-top: 20px;">
                <strong>Next Steps:</strong><br>
                - Monitor your email for responses from {application['company']}<br>
                - Check the job site for application status updates<br>
                - Prepare for potential interview questions
            </p>
            
            <p style="color: #666; font-size: 12px; margin-top: 30px;">
                This email was sent by your AI Job Application Agent<br>
                Session ID: {application.get('metadata', {}).get('session_id', 'N/A')}
            </p>
        </body>
        </html>
        """
        
        return self._send_email(subject, body, html=True)
    
    def send_daily_summary(self, summary_data: Dict) -> bool:
        """
        Send daily summary email with all applications submitted.
        
        Args:
            summary_data: Summary of the day's activity
            
        Returns:
            True if email sent successfully
        """
        submitted = summary_data.get('applications_submitted', [])
        skipped = summary_data.get('applications_skipped', [])
        total_found = summary_data.get('total_jobs_found', 0)
        
        subject = f"📊 Daily Job Application Summary - {len(submitted)} Applications Submitted"
        
        # Build submitted applications table
        submitted_table = ""
        if submitted:
            submitted_table = "<h3>✅ Applications Submitted</h3><table style='border-collapse: collapse; width: 100%;'>"
            submitted_table += """
                <tr style='background-color: #f2f2f2;'>
                    <th style='padding: 8px; border: 1px solid #ddd;'>Company</th>
                    <th style='padding: 8px; border: 1px solid #ddd;'>Job Title</th>
                    <th style='padding: 8px; border: 1px solid #ddd;'>Job Site</th>
                    <th style='padding: 8px; border: 1px solid #ddd;'>Link</th>
                </tr>
            """
            for app in submitted:
                submitted_table += f"""
                <tr>
                    <td style='padding: 8px; border: 1px solid #ddd;'>{app['company']}</td>
                    <td style='padding: 8px; border: 1px solid #ddd;'>{app['job_title']}</td>
                    <td style='padding: 8px; border: 1px solid #ddd;'>{app['job_site']}</td>
                    <td style='padding: 8px; border: 1px solid #ddd;'>
                        <a href='{app['job_url']}'>View</a>
                    </td>
                </tr>
                """
            submitted_table += "</table>"
        
        # Build skipped applications summary
        skipped_summary = ""
        if skipped:
            skipped_summary = f"""
            <h3>⏭️ Applications Skipped</h3>
            <p>{len(skipped)} applications were skipped due to duplicate or cooldown rules:</p>
            <ul>
            """
            for skip in skipped[:10]:  # Show first 10
                job = skip['job']
                skipped_summary += f"<li>{job['job_title']} at {job['company']} ({skip['reason']})</li>"
            
            if len(skipped) > 10:
                skipped_summary += f"<li>...and {len(skipped) - 10} more</li>"
            
            skipped_summary += "</ul>"
        
        body = f"""
        <html>
        <body>
            <h2>📊 Daily Job Application Summary</h2>
            <p><strong>Date:</strong> {datetime.now().strftime('%B %d, %Y')}</p>
            
            <div style='background-color: #f8f9fa; padding: 15px; border-radius: 5px; margin: 20px 0;'>
                <h3>Summary Statistics</h3>
                <ul style='list-style: none; padding: 0;'>
                    <li>🔍 <strong>Total Jobs Found:</strong> {total_found}</li>
                    <li>✅ <strong>Applications Submitted:</strong> {len(submitted)}</li>
                    <li>⏭️ <strong>Applications Skipped:</strong> {len(skipped)}</li>
                </ul>
            </div>
            
            {submitted_table}
            
            {skipped_summary}
            
            <div style='margin-top: 30px; padding: 15px; background-color: #e7f3ff; border-radius: 5px;'>
                <h3>💡 Tips for Success</h3>
                <ul>
                    <li>Check your email regularly for interview requests</li>
                    <li>Research companies before potential interviews</li>
                    <li>Update your LinkedIn profile if not already done</li>
                    <li>Prepare your interview stories and examples</li>
                </ul>
            </div>
            
            <p style='color: #666; font-size: 12px; margin-top: 30px;'>
                This email was sent by your AI Job Application Agent<br>
                Session ID: {summary_data.get('session_id', 'N/A')}
            </p>
        </body>
        </html>
        """
        
        return self._send_email(subject, body, html=True)
    
    def _send_email(self, subject: str, body: str, html: bool = False) -> bool:
        """
        Internal method to send email via SMTP.
        
        Args:
            subject: Email subject
            body: Email body
            html: Whether body is HTML
            
        Returns:
            True if sent successfully
        """
        try:
            # Create message
            msg = MIMEMultipart('alternative')
            msg['From'] = self.smtp_user
            msg['To'] = self.notification_email
            msg['Subject'] = subject
            
            # Attach body
            if html:
                msg.attach(MIMEText(body, 'html'))
            else:
                msg.attach(MIMEText(body, 'plain'))
            
            # Send via SMTP
            with smtplib.SMTP(self.smtp_host, self.smtp_port) as server:
                server.starttls()
                server.login(self.smtp_user, self.smtp_password)
                server.send_message(msg)
            
            logger.info(f"Email sent successfully: {subject}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send email: {str(e)}")
            return False
