"""
Alert management system using Twilio for SMS/MMS notifications
"""

import os
from datetime import datetime
from twilio.rest import Client


class AlertManager:
    def __init__(self):
        """
        Initialize Twilio alert system
        
        Required environment variables:
            TWILIO_ACCOUNT_SID: Your Twilio account SID
            TWILIO_AUTH_TOKEN: Your Twilio auth token
            TWILIO_PHONE_NUMBER: Your Twilio phone number (format: +1234567890)
            ALERT_PHONE_NUMBER: Your personal phone number to receive alerts
        """
        
        # Load credentials from environment variables
        self.account_sid = os.getenv('TWILIO_ACCOUNT_SID')
        self.auth_token = os.getenv('TWILIO_AUTH_TOKEN')
        self.twilio_number = os.getenv('TWILIO_PHONE_NUMBER')
        self.alert_number = os.getenv('ALERT_PHONE_NUMBER')
        
        # Check if credentials are set
        self.enabled = all([
            self.account_sid,
            self.auth_token,
            self.twilio_number,
            self.alert_number
        ])
        
        if self.enabled:
            try:
                self.client = Client(self.account_sid, self.auth_token)
                print("✓ Twilio alerts enabled")
            except Exception as e:
                print(f"⚠️  Twilio initialization failed: {e}")
                self.enabled = False
        else:
            print("⚠️  Twilio alerts disabled - missing credentials")
            print("   Set environment variables:")
            print("   - TWILIO_ACCOUNT_SID")
            print("   - TWILIO_AUTH_TOKEN")
            print("   - TWILIO_PHONE_NUMBER")
            print("   - ALERT_PHONE_NUMBER")
    
    def send_sms(self, message):
        """
        Send SMS alert
        
        Args:
            message: Text message to send
            
        Returns:
            success: Boolean indicating if message was sent
        """
        
        if not self.enabled:
            print(f"[ALERT DISABLED] {message}")
            return False
        
        try:
            msg = self.client.messages.create(
                body=message,
                from_=self.twilio_number,
                to=self.alert_number
            )
            print(f"✓ SMS sent: {msg.sid}")
            return True
            
        except Exception as e:
            print(f"✗ Failed to send SMS: {e}")
            return False
    
    def send_mms(self, message, image_path):
        """
        Send MMS alert with image
        
        Args:
            message: Text message to send
            image_path: Path to image file
            
        Returns:
            success: Boolean indicating if message was sent
        """
        
        if not self.enabled:
            print(f"[ALERT DISABLED] {message}")
            return False
        
        try:
            # Note: For this to work, image needs to be publicly accessible
            # You might need to upload to a cloud service first
            # For now, we'll send SMS only
            
            msg = self.client.messages.create(
                body=f"{message}\n[Image saved locally: {image_path}]",
                from_=self.twilio_number,
                to=self.alert_number
            )
            print(f"✓ Alert sent: {msg.sid}")
            return True
            
        except Exception as e:
            print(f"✗ Failed to send alert: {e}")
            return False
    
    def send_unknown_face_alert(self, image_path=None):
        """
        Send alert when unknown face is detected
        
        Args:
            image_path: Path to saved image of unknown face
        """
        
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        message = f"🚨 EyesPi Security Alert!\n\nUnknown face detected at {timestamp}"
        
        if image_path:
            return self.send_mms(message, image_path)
        else:
            return self.send_sms(message)
    
    def send_system_status(self, status_info):
        """
        Send system status update
        
        Args:
            status_info: Dictionary with system status
        """
        
        message = "📊 EyesPi Status Report\n\n"
        message += f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
        
        for key, value in status_info.items():
            message += f"{key}: {value}\n"
        
        return self.send_sms(message)
    
    def send_startup_notification(self):
        """Send notification when system starts"""
        
        message = f"✓ EyesPi Security System Started\n{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
        return self.send_sms(message)
