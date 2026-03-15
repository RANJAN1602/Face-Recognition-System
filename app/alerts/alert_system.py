"""
Face Recognition Surveillance System - Alert Module
=====================================================
Implements alert and notification system for matches.
"""

import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.image import MIMEImage
from datetime import datetime
from typing import List, Optional, Dict, Any
from dataclasses import dataclass
import logging
logger = logging.getLogger(__name__)
import os
from pathlib import Path

try:
    from flask_mail import Mail, Message
    FLASK_MAIL_AVAILABLE = True
except ImportError:
    FLASK_MAIL_AVAILABLE = False


@dataclass
class AlertData:
    """Data structure for alerts."""
    alert_type: str
    person_id: int
    person_name: str
    location: str
    timestamp: datetime
    confidence: float
    image_path: Optional[str] = None
    additional_info: Optional[Dict[str, Any]] = None


class AlertManager:
    """
    Manages alert notifications for the surveillance system.
    Supports email, SMS, and in-app notifications.
    """
    
    def __init__(self, app=None):
        """
        Initialize the alert manager.
        
        Args:
            app: Flask application instance
        """
        self.app = app
        self.mail = None
        self.email_enabled = False
        self.sms_enabled = False
        
        if app:
            self.init_app(app)
    
    def init_app(self, app):
        """
        Initialize with Flask app.
        
        Args:
            app: Flask application instance
        """
        self.app = app
        
        # Initialize email
        if FLASK_MAIL_AVAILABLE:
            self.mail = Mail(app)
            self.email_enabled = app.config.get('ALERT_EMAIL_ENABLED', False)
        
        self.sms_enabled = app.config.get('ALERT_SMS_ENABLED', False)
        
        logger.info(f"Alert manager initialized (email={self.email_enabled}, sms={self.sms_enabled})")
    
    def send_alert(self, alert_data: AlertData, recipients: List[str]) -> bool:
        """
        Send alert to specified recipients.
        
        Args:
            alert_data: Alert information
            recipients: List of recipient emails
        
        Returns:
            True if alert sent successfully
        """
        success = True
        
        if self.email_enabled and recipients:
            success = self._send_email_alert(alert_data, recipients)
        
        # Log the alert
        self._log_alert(alert_data)
        
        return success
    
    def _send_email_alert(self, alert_data: AlertData, recipients: List[str]) -> bool:
        """
        Send email alert.
        
        Args:
            alert_data: Alert data
            recipients: List of email addresses
        
        Returns:
            True if email sent successfully
        """
        try:
            subject = self._generate_email_subject(alert_data)
            html_body = self._generate_email_body(alert_data)
            
            msg = Message(
                subject=subject,
                recipients=recipients,
                html=html_body
            )
            
            # Attach image if available
            if alert_data.image_path and os.path.exists(alert_data.image_path):
                with open(alert_data.image_path, 'rb') as f:
                    msg.attach(
                        'detection.jpg',
                        'image/jpeg',
                        f.read()
                    )
            
            self.mail.send(msg)
            logger.info(f"Email alert sent to {len(recipients)} recipient(s)")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send email alert: {e}")
            return False
    
    def _generate_email_subject(self, alert_data: AlertData) -> str:
        """Generate email subject line."""
        if alert_data.alert_type == 'match_found':
            return f"🚨 ALERT: Missing Person Match Found - {alert_data.person_name}"
        elif alert_data.alert_type == 'new_sighting':
            return f"📍 New Sighting Reported - {alert_data.person_name}"
        else:
            return f"Face Recognition Alert - {alert_data.person_name}"
    
    def _generate_email_body(self, alert_data: AlertData) -> str:
        """Generate HTML email body."""
        html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <style>
                body {{ font-family: Arial, sans-serif; margin: 0; padding: 20px; background-color: #f5f5f5; }}
                .container {{ max-width: 600px; margin: 0 auto; background-color: white; padding: 30px; border-radius: 10px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }}
                .header {{ background-color: #dc3545; color: white; padding: 20px; border-radius: 10px 10px 0 0; margin: -30px -30px 20px -30px; text-align: center; }}
                .alert-badge {{ display: inline-block; background-color: #ffc107; color: #212529; padding: 5px 15px; border-radius: 20px; font-weight: bold; margin-bottom: 15px; }}
                .info-table {{ width: 100%; border-collapse: collapse; margin: 20px 0; }}
                .info-table td {{ padding: 10px; border-bottom: 1px solid #eee; }}
                .info-table td:first-child {{ font-weight: bold; width: 40%; color: #666; }}
                .confidence {{ font-size: 24px; font-weight: bold; color: #28a745; }}
                .footer {{ margin-top: 30px; padding-top: 20px; border-top: 1px solid #eee; color: #666; font-size: 12px; text-align: center; }}
                .button {{ display: inline-block; background-color: #007bff; color: white; padding: 12px 30px; text-decoration: none; border-radius: 5px; margin-top: 20px; }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1>🔔 Face Recognition Alert</h1>
                </div>
                
                <div class="alert-badge">{alert_data.alert_type.replace('_', ' ').upper()}</div>
                
                <h2>Person Identified: {alert_data.person_name}</h2>
                
                <table class="info-table">
                    <tr>
                        <td>Location:</td>
                        <td>{alert_data.location}</td>
                    </tr>
                    <tr>
                        <td>Date & Time:</td>
                        <td>{alert_data.timestamp.strftime('%B %d, %Y at %I:%M %p')}</td>
                    </tr>
                    <tr>
                        <td>Match Confidence:</td>
                        <td><span class="confidence">{alert_data.confidence * 100:.1f}%</span></td>
                    </tr>
                    <tr>
                        <td>Person ID:</td>
                        <td>#{alert_data.person_id}</td>
                    </tr>
                </table>
                
                <p>A potential match has been detected by the Face Recognition Surveillance System. 
                Please verify this sighting and take appropriate action.</p>
                
                <p><strong>Important:</strong> This is an automated alert. Please verify the match 
                before taking any action.</p>
                
                <div class="footer">
                    <p>This is an automated message from the Face Recognition Surveillance System.</p>
                    <p>Please do not reply to this email.</p>
                </div>
            </div>
        </body>
        </html>
        """
        return html
    
    def _log_alert(self, alert_data: AlertData):
        """Log alert to system."""
        logger.info(
            f"Alert: type={alert_data.alert_type}, "
            f"person={alert_data.person_name}, "
            f"location={alert_data.location}, "
            f"confidence={alert_data.confidence:.2f}"
        )


class NotificationService:
    """
    Service for managing different types of notifications.
    """
    
    def __init__(self, alert_manager: AlertManager):
        """
        Initialize notification service.
        
        Args:
            alert_manager: AlertManager instance
        """
        self.alert_manager = alert_manager
        self.notification_queue: List[Dict[str, Any]] = []
    
    def create_match_notification(
        self,
        person_id: int,
        person_name: str,
        location: str,
        confidence: float,
        image_path: Optional[str] = None,
        recipients: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Create a match notification.
        
        Args:
            person_id: ID of the matched person
            person_name: Name of the matched person
            location: Location of sighting
            confidence: Match confidence score
            image_path: Path to captured image
            recipients: List of notification recipients
        
        Returns:
            Notification data
        """
        alert_data = AlertData(
            alert_type='match_found',
            person_id=person_id,
            person_name=person_name,
            location=location,
            timestamp=datetime.utcnow(),
            confidence=confidence,
            image_path=image_path
        )
        
        notification = {
            'id': len(self.notification_queue) + 1,
            'type': 'match_found',
            'alert_data': alert_data,
            'recipients': recipients or [],
            'status': 'pending',
            'created_at': datetime.utcnow()
        }
        
        self.notification_queue.append(notification)
        
        # Send immediately if recipients are provided
        if recipients:
            success = self.alert_manager.send_alert(alert_data, recipients)
            notification['status'] = 'sent' if success else 'failed'
        
        return notification
    
    def get_pending_notifications(self) -> List[Dict[str, Any]]:
        """Get all pending notifications."""
        return [n for n in self.notification_queue if n['status'] == 'pending']
    
    def mark_notification_sent(self, notification_id: int):
        """Mark a notification as sent."""
        for notification in self.notification_queue:
            if notification['id'] == notification_id:
                notification['status'] = 'sent'
                notification['sent_at'] = datetime.utcnow()
                break


class SMTPAlertSender:
    """
    Direct SMTP email sender for environments without Flask-Mail.
    """
    
    def __init__(
        self,
        smtp_server: str,
        smtp_port: int,
        username: str,
        password: str,
        use_tls: bool = True
    ):
        """
        Initialize SMTP sender.
        
        Args:
            smtp_server: SMTP server address
            smtp_port: SMTP server port
            username: SMTP username
            password: SMTP password
            use_tls: Whether to use TLS
        """
        self.smtp_server = smtp_server
        self.smtp_port = smtp_port
        self.username = username
        self.password = password
        self.use_tls = use_tls
    
    def send_email(
        self,
        to_addresses: List[str],
        subject: str,
        body: str,
        html_body: Optional[str] = None,
        attachments: Optional[List[Dict[str, Any]]] = None
    ) -> bool:
        """
        Send email via SMTP.
        
        Args:
            to_addresses: List of recipient emails
            subject: Email subject
            body: Plain text body
            html_body: HTML body
            attachments: List of attachment dicts with 'name', 'data', 'type'
        
        Returns:
            True if email sent successfully
        """
        try:
            msg = MIMEMultipart('alternative')
            msg['Subject'] = subject
            msg['From'] = self.username
            msg['To'] = ', '.join(to_addresses)
            
            # Add plain text body
            msg.attach(MIMEText(body, 'plain'))
            
            # Add HTML body if provided
            if html_body:
                msg.attach(MIMEText(html_body, 'html'))
            
            # Add attachments
            if attachments:
                for attachment in attachments:
                    if attachment['type'].startswith('image/'):
                        img = MIMEImage(attachment['data'])
                        img.add_header('Content-Disposition', 'attachment', 
                                      filename=attachment['name'])
                        msg.attach(img)
            
            # Connect and send
            with smtplib.SMTP(self.smtp_server, self.smtp_port) as server:
                if self.use_tls:
                    server.starttls()
                server.login(self.username, self.password)
                server.sendmail(self.username, to_addresses, msg.as_string())
            
            logger.info(f"Email sent successfully to {to_addresses}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send email: {e}")
            return False
