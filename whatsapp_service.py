import requests
import logging
from typing import Dict, List, Optional
from django.conf import settings
from .constants import *

logger = logging.getLogger(__name__)


class WhatsAppService:
    """Service class for WhatsApp Business API interactions"""
    
    def __init__(self):
        self.api_url = f"https://graph.facebook.com/v21.0/{settings.WHATSAPP_PHONE_NUMBER_ID}/messages"
        self.headers = {
            'Authorization': f'Bearer {settings.WHATSAPP_ACCESS_TOKEN}',
            'Content-Type': 'application/json'
        }
    
    def send_message(self, to: str, message_data: Dict) -> Optional[Dict]:
        """
        Send message to WhatsApp user
        
        Args:
            to: Recipient phone number
            message_data: Message payload
            
        Returns:
            Response from WhatsApp API
        """
        try:
            payload = {
                "messaging_product": "whatsapp",
                "recipient_type": "individual",
                "to": to,
                **message_data
            }
            
            response = requests.post(
                self.api_url,
                headers=self.headers,
                json=payload,
                timeout=30
            )
            
            response.raise_for_status()
            result = response.json()
            
            logger.info(f"Message sent successfully to {to}: {result}")
            return result
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Error sending message to {to}: {str(e)}")
            if hasattr(e.response, 'text'):
                logger.error(f"Response: {e.response.text}")
            return None
    
    def send_text_message(self, to: str, text: str, preview_url: bool = False) -> Optional[Dict]:
        """Send simple text message"""
        message_data = {
            "type": "text",
            "text": {
                "preview_url": preview_url,
                "body": text
            }
        }
        return self.send_message(to, message_data)
    
    def send_interactive_buttons(
        self, 
        to: str, 
        body_text: str, 
        buttons: List[Dict],
        header_text: Optional[str] = None,
        footer_text: Optional[str] = None
    ) -> Optional[Dict]:
        """
        Send interactive button message (max 3 buttons)
        
        Args:
            to: Recipient phone number
            body_text: Main message text
            buttons: List of button dicts with 'id' and 'title'
            header_text: Optional header text
            footer_text: Optional footer text
        """
        if len(buttons) > 3:
            logger.warning("WhatsApp supports max 3 buttons. Truncating.")
            buttons = buttons[:3]
        
        action_buttons = []
        for idx, button in enumerate(buttons):
            action_buttons.append({
                "type": "reply",
                "reply": {
                    "id": button.get('id', f"btn_{idx}"),
                    "title": button['title'][:20]  # Max 20 chars
                }
            })
        
        interactive_data = {
            "type": "interactive",
            "interactive": {
                "type": "button",
                "body": {
                    "text": body_text
                },
                "action": {
                    "buttons": action_buttons
                }
            }
        }
        
        if header_text:
            interactive_data["interactive"]["header"] = {
                "type": "text",
                "text": header_text
            }
        
        if footer_text:
            interactive_data["interactive"]["footer"] = {
                "text": footer_text
            }
        
        return self.send_message(to, interactive_data)
    
    def send_interactive_list(
        self,
        to: str,
        body_text: str,
        button_text: str,
        sections: List[Dict],
        header_text: Optional[str] = None,
        footer_text: Optional[str] = None
    ) -> Optional[Dict]:
        """
        Send interactive list message
        
        Args:
            to: Recipient phone number
            body_text: Main message text
            button_text: Button text to open list
            sections: List of section dicts containing rows
            header_text: Optional header text
            footer_text: Optional footer text
        """
        interactive_data = {
            "type": "interactive",
            "interactive": {
                "type": "list",
                "body": {
                    "text": body_text
                },
                "action": {
                    "button": button_text[:20],  # Max 20 chars
                    "sections": sections
                }
            }
        }
        
        if header_text:
            interactive_data["interactive"]["header"] = {
                "type": "text",
                "text": header_text
            }
        
        if footer_text:
            interactive_data["interactive"]["footer"] = {
                "text": footer_text
            }
        
        return self.send_message(to, interactive_data)
    
    def send_main_menu(self, to: str, name: Optional[str] = None) -> Optional[Dict]:
        """Send main menu with options"""
        greeting = f"Hello {name}! " if name else ""
        
        sections = [{
            "title": "Main Menu",
            "rows": [
                {
                    "id": "new_application",
                    "title": "New Application",
                    "description": "Start a new loan application"
                },
                {
                    "id": "check_status",
                    "title": "Check Status",
                    "description": "Check your application status"
                },
                {
                    "id": "enquiry",
                    "title": "General Enquiry",
                    "description": "Ask us anything"
                }
            ]
        }, {
            "title": "Account",
            "rows": [
                {
                    "id": "login",
                    "title": "Login",
                    "description": "Access your account"
                },
                {
                    "id": "register",
                    "title": "Register",
                    "description": "Create a new account"
                },
                {
                    "id": "help",
                    "title": "Help & Support",
                    "description": "Get help"
                }
            ]
        }]
        
        return self.send_interactive_list(
            to=to,
            body_text=f"{greeting}{WELCOME_MESSAGE}",
            button_text="📋 Select Option",
            sections=sections,
            footer_text="Type 'menu' anytime to see this menu"
        )
    
    def send_choice_list(
        self, 
        to: str, 
        prompt: str, 
        choices: List[str],
        title: str = "Select Option"
    ) -> Optional[Dict]:
        """Send a list of choices"""
        rows = []
        for idx, choice in enumerate(choices[:10]):  # Max 10 items per section
            rows.append({
                "id": f"choice_{idx}",
                "title": choice[:24],  # Max 24 chars
                "description": ""
            })
        
        sections = [{
            "title": title,
            "rows": rows
        }]
        
        return self.send_interactive_list(
            to=to,
            body_text=prompt,
            button_text="Select",
            sections=sections
        )
    
    def send_confirmation_buttons(
        self, 
        to: str, 
        message: str,
        confirm_text: str = "✅ Confirm",
        cancel_text: str = "❌ Cancel"
    ) -> Optional[Dict]:
        """Send confirmation buttons"""
        buttons = [
            {"id": "confirm", "title": confirm_text},
            {"id": "cancel", "title": cancel_text}
        ]
        
        return self.send_interactive_buttons(
            to=to,
            body_text=message,
            buttons=buttons
        )
    
    def send_document_request(self, to: str, document_type: str) -> Optional[Dict]:
        """Request document upload"""
        message = f"""
            📄 *Document Upload Required*

            Please upload your {document_type}.

            *Accepted formats:*
            • PDF
            • JPG/JPEG
            • PNG

            *Tips:*
            • Ensure the document is clear and readable
            • File size should be under 16MB
            • Both sides if applicable

            Send the document as an attachment.
            """
        return self.send_text_message(to, message)
    
    def mark_as_read(self, message_id: str) -> Optional[Dict]:
        """Mark message as read"""
        try:
            url = f"https://graph.facebook.com/v21.0/{settings.WHATSAPP_PHONE_NUMBER_ID}/messages"
            payload = {
                "messaging_product": "whatsapp",
                "status": "read",
                "message_id": message_id
            }
            
            response = requests.post(url, headers=self.headers, json=payload, timeout=10)
            response.raise_for_status()
            return response.json()
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Error marking message as read: {str(e)}")
            return None
    
    def send_reaction(self, to: str, message_id: str, emoji: str) -> Optional[Dict]:
        """React to a message with emoji"""
        message_data = {
            "type": "reaction",
            "reaction": {
                "message_id": message_id,
                "emoji": emoji
            }
        }
        return self.send_message(to, message_data)
    
    def download_media(self, media_id: str) -> Optional[bytes]:
        """Download media file from WhatsApp"""
        try:
            # Get media URL
            url = f"https://graph.facebook.com/v21.0/{media_id}"
            response = requests.get(url, headers=self.headers, timeout=30)
            response.raise_for_status()
            media_data = response.json()
            
            # Download media
            media_url = media_data.get('url')
            if not media_url:
                return None
            
            media_response = requests.get(media_url, headers=self.headers, timeout=60)
            media_response.raise_for_status()
            
            return media_response.content
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Error downloading media {media_id}: {str(e)}")
            return None
    
    def send_template_message(
        self, 
        to: str, 
        template_name: str, 
        language_code: str = "en",
        components: Optional[List[Dict]] = None
    ) -> Optional[Dict]:
        """Send template message"""
        message_data = {
            "type": "template",
            "template": {
                "name": template_name,
                "language": {
                    "code": language_code
                }
            }
        }
        
        if components:
            message_data["template"]["components"] = components
        
        return self.send_message(to, message_data)