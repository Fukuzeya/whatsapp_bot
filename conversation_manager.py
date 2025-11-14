import re
import logging
from datetime import datetime
from typing import Dict, Tuple, Optional
from django.utils import timezone
from .models import ConversationState, WhatsAppApplication, UserProfile
from .constants import *
from .whatsapp_service import WhatsAppService

logger = logging.getLogger(__name__)


class ConversationManager:
    """Manages conversation flow and state transitions"""
    
    def __init__(self):
        self.whatsapp = WhatsAppService()
    
    def get_or_create_state(self, phone_number: str) -> ConversationState:
        """Get or create conversation state for user"""
        state, created = ConversationState.objects.get_or_create(
            phone_number=phone_number,
            defaults={'current_step': 'INITIAL', 'is_active': True}
        )
        
        if created:
            logger.info(f"Created new conversation state for {phone_number}")
        
        return state
    
    def process_message(
        self, 
        phone_number: str, 
        message_text: str,
        message_type: str = 'text',
        media_id: Optional[str] = None
    ) -> Dict:
        """
        Process incoming message and determine response
        
        Returns:
            Dict with 'success', 'message', and 'next_step'
        """
        state = self.get_or_create_state(phone_number)
        
        # Check for global commands
        command = message_text.lower().strip()
        
        if command == 'menu':
            self.send_main_menu(phone_number, state)
            state.current_step = 'MENU'
            state.save()
            return {'success': True, 'message': 'Menu sent', 'next_step': 'MENU'}
        
        if command == 'cancel':
            return self.handle_cancel(phone_number, state)
        
        if command == 'back':
            return self.handle_back(phone_number, state)
        
        if command == 'help':
            self.whatsapp.send_text_message(phone_number, HELP_MESSAGES['GENERAL'])
            return {'success': True, 'message': 'Help sent', 'next_step': state.current_step}
        
        # Process based on current step
        return self.process_step(phone_number, state, message_text, message_type, media_id)
    
    def process_step(
        self,
        phone_number: str,
        state: ConversationState,
        message_text: str,
        message_type: str,
        media_id: Optional[str]
    ) -> Dict:
        """Process message based on current conversation step"""
        
        current_step = state.current_step
        
        # Initial/Menu steps
        if current_step == 'INITIAL':
            return self.handle_initial(phone_number, state)
        
        if current_step == 'MENU':
            return self.handle_menu_selection(phone_number, state, message_text)
        
        # Registration/Login
        if current_step == 'REGISTER':
            return self.handle_registration(phone_number, state, message_text)
        
        if current_step == 'LOGIN':
            return self.handle_login(phone_number, state, message_text)
        
        # Application steps
        if current_step.startswith('UPLOAD_'):
            return self.handle_document_upload(phone_number, state, message_type, media_id)
        
        # Product and Loan steps
        if current_step == 'PRODUCT_SELECTION':
            return self.handle_product_selection(phone_number, state, message_text)
        
        if current_step == 'TENURE_SELECTION':
            return self.handle_tenure_selection(phone_number, state, message_text)
        
        if current_step == 'INSTALLMENT_CONFIRMATION':
            return self.handle_installment_confirmation(phone_number, state, message_text)
        
        # General data collection
        return self.handle_data_collection(phone_number, state, message_text, current_step)
    
    def handle_initial(self, phone_number: str, state: ConversationState) -> Dict:
        """Handle initial contact with data protection"""
        # Check if user has seen data protection notice
        if state.application_data.get('privacy_acknowledged'):
            self.whatsapp.send_text_message(phone_number, DATA_PROTECTION_NOTICE)
            state.application_data['privacy_acknowledged_shown'] = True
            state.save()
            return {'success': True, 'message': 'Privacy notice sent', 'next_step': 'INITIAL'}
        
        # Show main entry menu
        self.send_entry_menu(phone_number)
        state.current_step = 'MENU'
        state.save()
        return {'success': True, 'message': 'Welcome sent', 'next_step': 'MENU'}
    
    def send_entry_menu(self, phone_number: str):
        """Send entry menu with login, register, help options"""
        buttons = [
            {"id": "login", "title": "🔐 Login"},
            {"id": "register", "title": "📋 Register"},
            {"id": "help", "title": "❓ Help"}
        ]
        
        self.whatsapp.send_interactive_buttons(
            phone_number,
            WELCOME_MESSAGE,
            buttons,
            footer_text="New here? Register to get started!"
        )
    
    def send_main_menu(self, phone_number: str, state: ConversationState):
        """Send main menu after login"""
        try:
            user_profile = UserProfile.objects.get(phone_number=phone_number)
            name = user_profile.name.split()[0]  # First name
        except UserProfile.DoesNotExist:
            # User not logged in, send entry menu
            self.send_entry_menu(phone_number)
            return
        
        sections = [{
            "title": "Applications",
            "rows": [
                {
                    "id": "new_app",
                    "title": "➕ New Application",
                    "description": "Start a new loan application"
                },
                {
                    "id": "my_apps",
                    "title": "📋 My Applications",
                    "description": "View your application history"
                },
                {
                    "id": "check_status",
                    "title": "📊 Check Status",
                    "description": "Check latest application status"
                }
            ]
        }, {
            "title": "Account",
            "rows": [
                {
                    "id": "profile",
                    "title": "👤 My Profile",
                    "description": "View and edit your profile"
                },
                {
                    "id": "help",
                    "title": "💁 Help & Support",
                    "description": "Get help and FAQs"
                }
            ]
        }]
        
        self.whatsapp.send_interactive_list(
            to=phone_number,
            body_text=f"Hello {name}! 👋\n\nWhat would you like to do today?",
            button_text="📋 Menu Options",
            sections=sections,
            footer_text="Type 'help' anytime for assistance"
        )
    
    def handle_menu_selection(
        self, 
        phone_number: str, 
        state: ConversationState, 
        selection: str
    ) -> Dict:
        """Handle main menu selection"""
        selection_lower = selection.lower().strip()
        
        # Handle privacy acknowledgment
        if state.application_data.get('privacy_acknowledged_shown') and not state.application_data.get('privacy_acknowledged'):
            if 'agree' in selection_lower or 'accept' in selection_lower or 'yes' in selection_lower:
                state.application_data['privacy_acknowledged'] = True
                state.save()
                self.send_entry_menu(phone_number)
                return {'success': True, 'message': 'Privacy acknowledged', 'next_step': 'MENU'}
            elif 'privacy' in selection_lower or 'policy' in selection_lower:
                self.whatsapp.send_text_message(
                    phone_number,
                    "📄 Full privacy policy: https://quickloan.com/privacy\n\nType 'agree' to continue."
                )
                return {'success': True, 'message': 'Privacy policy sent', 'next_step': 'MENU'}
            else:
                self.whatsapp.send_text_message(
                    phone_number,
                    "Please type 'agree' to accept our privacy policy and continue, or 'privacy' to read the full policy."
                )
                return {'success': False, 'message': 'Awaiting privacy consent', 'next_step': 'MENU'}
        
        # New application
        if 'new' in selection_lower and 'app' in selection_lower:
            return self.start_new_application(phone_number, state)
        
        # My applications / history
        if 'my' in selection_lower or 'history' in selection_lower or 'applications' in selection_lower:
            return self.show_application_history(phone_number, state)
        
        # Check status
        if 'status' in selection_lower or 'check' in selection_lower:
            return self.check_application_status(phone_number, state)
        
        # Profile
        if 'profile' in selection_lower or 'account' in selection_lower:
            return self.show_profile(phone_number, state)
        
        # Login
        if 'login' in selection_lower:
            state.current_step = 'LOGIN'
            state.application_data = {}
            state.retry_count = 0
            state.save()
            self.whatsapp.send_text_message(
                phone_number,
                "🔐 *Login*\n\nPlease enter your National ID number:\n\n_Format: XX-XXXXXXX-X-XX_"
            )
            return {'success': True, 'message': 'Login started', 'next_step': 'LOGIN'}
        
        # Register
        if 'register' in selection_lower or 'sign' in selection_lower:
            state.current_step = 'REGISTER'
            state.application_data = {'registration': {}}
            state.retry_count = 0
            state.save()
            self.whatsapp.send_text_message(
                phone_number,
                "📋 *Registration*\n\nLet's create your account!\n\nPlease enter your full name:"
            )
            return {'success': True, 'message': 'Registration started', 'next_step': 'REGISTER'}
        
        # Help
        if 'help' in selection_lower or 'support' in selection_lower:
            self.whatsapp.send_text_message(phone_number, HELP_MESSAGES['GENERAL'])
            return {'success': True, 'message': 'Help sent', 'next_step': 'MENU'}
        
        # Invalid selection
        self.whatsapp.send_text_message(
            phone_number,
            "❌ Invalid selection. Please choose an option from the menu."
        )
        self.send_main_menu(phone_number, state)
        return {'success': False, 'message': 'Invalid selection', 'next_step': 'MENU'}
    
    def handle_registration(self, phone_number: str, state: ConversationState, message_text: str) -> Dict:
        """Handle user registration flow"""
        if 'registration' not in state.application_data:
            state.application_data['registration'] = {}
            state.save()
        
        reg_data = state.application_data['registration']
        
        # Step 1: Collect name
        if 'name' not in reg_data:
            if len(message_text.strip()) < 3:
                self.whatsapp.send_text_message(
                    phone_number,
                    "❌ Please enter a valid full name (at least 3 characters)."
                )
                return {'success': False, 'message': 'Invalid name', 'next_step': 'REGISTER'}
            
            reg_data['name'] = message_text.strip()
            state.application_data['registration'] = reg_data
            state.save()
            
            self.whatsapp.send_text_message(
                phone_number,
                "📝 Great! Now please enter your National ID number:\n\n_Format: XX-XXXXXXX-X-XX (e.g., 63-123456A78)_"
            )
            return {'success': True, 'message': 'Name saved', 'next_step': 'REGISTER'}
        
        # Step 2: Collect National ID
        elif 'national_id' not in reg_data:
            # Validate national ID format
            pattern = r'^\d{2}-\d{6,7}[A-Z]\d{2}$'
            if not re.match(pattern, message_text.strip()):
                self.whatsapp.send_text_message(
                    phone_number,
                    "❌ Invalid National ID format.\n\nPlease use format: XX-XXXXXXX-X-XX\nExample: 63-123456A78"
                )
                return {'success': False, 'message': 'Invalid ID', 'next_step': 'REGISTER'}
            
            # Check if ID already registered
            if UserProfile.objects.filter(national_id=message_text.strip()).exists():
                self.whatsapp.send_text_message(
                    phone_number,
                    "⚠️ This National ID is already registered.\n\nType 'login' to access your account."
                )
                state.current_step = 'MENU'
                state.application_data = {}
                state.save()
                return {'success': False, 'message': 'ID exists', 'next_step': 'MENU'}
            
            reg_data['national_id'] = message_text.strip()
            state.application_data['registration'] = reg_data
            state.save()
            
            self.whatsapp.send_text_message(
                phone_number,
                "📧 Almost done! Please enter your email address:\n\n_Type 'skip' if you don't have one_"
            )
            return {'success': True, 'message': 'ID saved', 'next_step': 'REGISTER'}
        
        # Step 3: Collect Email and complete registration
        else:
            email = None
            if message_text.lower().strip() not in ['skip', 'nil', 'none']:
                # Validate email
                email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
                if not re.match(email_pattern, message_text.strip()):
                    self.whatsapp.send_text_message(
                        phone_number,
                        "❌ Invalid email format.\n\nPlease enter a valid email or type 'skip'."
                    )
                    return {'success': False, 'message': 'Invalid email', 'next_step': 'REGISTER'}
                email = message_text.strip()
            
            # Create user profile
            try:
                user_profile = UserProfile.objects.create(
                    phone_number=phone_number,
                    name=reg_data['name'],
                    national_id=reg_data['national_id'],
                    email=email,
                    is_active=True
                )
                
                # Send success message
                self.whatsapp.send_text_message(
                    phone_number,
                    REGISTRATION_SUCCESS.format(name=reg_data['name'])
                )
                
                # Reset state and show menu
                state.current_step = 'MENU'
                state.application_data = {}
                state.save()
                
                self.send_main_menu(phone_number, state)
                
                return {'success': True, 'message': 'Registration complete', 'next_step': 'MENU'}
                
            except Exception as e:
                logger.error(f"Error creating user profile: {str(e)}")
                self.whatsapp.send_text_message(
                    phone_number,
                    "❌ Registration failed. Please try again or contact support."
                )
                state.reset_conversation()
                return {'success': False, 'message': str(e), 'next_step': 'INITIAL'}
    
    def handle_login(self, phone_number: str, state: ConversationState, message_text: str) -> Dict:
        """Handle user login"""
        # Validate national ID format
        pattern = r'^\d{2}-\d{6,7}[A-Z]\d{2}$'
        if not re.match(pattern, message_text.strip()):
            state.increment_retry()
            
            if state.retry_count >= 3:
                self.whatsapp.send_text_message(
                    phone_number,
                    "⚠️ Too many invalid attempts.\n\nType 'menu' to start over."
                )
                state.reset_conversation()
                return {'success': False, 'message': 'Max retries', 'next_step': 'INITIAL'}
            
            self.whatsapp.send_text_message(
                phone_number,
                "❌ Invalid National ID format.\n\nPlease use format: XX-XXXXXXX-X-XX\nExample: 63-123456A78"
            )
            return {'success': False, 'message': 'Invalid format', 'next_step': 'LOGIN'}
        
        # Check if user exists
        try:
            user_profile = UserProfile.objects.get(
                national_id=message_text.strip(),
                phone_number=phone_number
            )
            
            # Update last login
            user_profile.update_last_login()
            
            # Send success message
            last_login = user_profile.last_login.strftime('%d/%m/%Y %H:%M') if user_profile.last_login else 'First time'
            self.whatsapp.send_text_message(
                phone_number,
                LOGIN_SUCCESS.format(name=user_profile.name, last_login=last_login)
            )
            
            # Show menu
            state.current_step = 'MENU'
            state.retry_count = 0
            state.save()
            
            self.send_main_menu(phone_number, state)
            
            return {'success': True, 'message': 'Login successful', 'next_step': 'MENU'}
            
        except UserProfile.DoesNotExist:
            state.increment_retry()
            
            if state.retry_count >= 3:
                self.whatsapp.send_text_message(
                    phone_number,
                    "⚠️ Account not found.\n\nWould you like to register instead? Type 'register'"
                )
                state.reset_conversation()
                return {'success': False, 'message': 'User not found', 'next_step': 'INITIAL'}
            
            self.whatsapp.send_text_message(
                phone_number,
                f"❌ No account found with this ID for your phone number.\n\nAttempts remaining: {3 - state.retry_count}\n\nType 'register' to create an account."
            )
            return {'success': False, 'message': 'User not found', 'next_step': 'LOGIN'}
    
    def start_new_application(self, phone_number: str, state: ConversationState) -> Dict:
        """Start new loan application - check if quick or full application needed"""
        # Check if user is registered
        try:
            user = UserProfile.objects.get(phone_number=phone_number)
            user.update_last_login()
        except UserProfile.DoesNotExist:
            self.whatsapp.send_text_message(
                phone_number,
                "⚠️ You need to register first.\n\nType 'register' to create an account."
            )
            state.current_step = 'MENU'
            state.save()
            return {'success': False, 'message': 'Not registered', 'next_step': 'MENU'}
        
        # Check if user has previous applications
        previous_apps = WhatsAppApplication.objects.filter(
            phone_number=phone_number
        ).order_by('-created_at')
        
        if previous_apps.exists():
            # User has previous applications - use quick application
            return self.start_quick_application(phone_number, state, previous_apps.first())
        else:
            # First-time applicant - full application
            return self.start_full_application(phone_number, state)
    
    def start_quick_application(self, phone_number: str, state: ConversationState, previous_app) -> Dict:
        """Quick application using data from previous application"""
        reference = WhatsAppApplication.generate_reference()
        
        # Copy data from previous application
        state.application_data = {
            'reference': reference,
            'phone_number': phone_number,
            'quick_application': True,
            'previous_app_id': str(previous_app.id),
            # Copy all personal data
            'title': previous_app.title,
            'gender': previous_app.gender,
            'forenames': previous_app.forenames,
            'surname': previous_app.surname,
            'national_id': previous_app.national_id,
            'date_of_birth': previous_app.date_of_birth.strftime('%d/%m/%Y'),
            'number_of_dependents': str(previous_app.number_of_dependents),
            'marital_status': previous_app.marital_status,
            'email': previous_app.email,
            # Bank info
            'bank': previous_app.bank,
            'account_name': previous_app.account_name,
            'branch_name': previous_app.branch_name,
            'account_number': previous_app.account_number,
            # Address
            'home_ownership': previous_app.home_ownership,
            'address': previous_app.address,
            'town': previous_app.town,
            'years_at_current_address': previous_app.years_at_current_address,
            # Employment
            'employer_name': previous_app.employer_name,
            'employer_address': previous_app.employer_address or '',
            'employer_phone': previous_app.employer_phone or '',
            'profession': previous_app.profession,
            'date_joined': previous_app.date_joined.strftime('%d/%m/%Y') if previous_app.date_joined else '',
            'ec_number': previous_app.ec_number,
            # Next of kin
            'nok_title': previous_app.next_of_kin_title,
            'nok_forenames': previous_app.next_of_kin_forenames,
            'nok_surname': previous_app.next_of_kin_surname,
            'nok_relationship': previous_app.next_of_kin_relationship,
            'nok_employer': previous_app.next_of_kin_employer,
            'nok_profession': previous_app.next_of_kin_profession,
            'nok_national_id': previous_app.next_of_kin_national_id,
            'nok_phone': previous_app.next_of_kin_phone,
            'nok_address': previous_app.next_of_kin_address,
        }
        
        # Start at product selection
        state.current_step = 'PRODUCT_SELECTION'
        state.retry_count = 0
        state.save()
        
        # Send quick application intro
        self.whatsapp.send_text_message(phone_number, QUICK_APPLICATION_INTRO)
        
        # Confirm details with user
        summary = f"""
📋 *We'll use your details from before:*

👤 {previous_app.forenames} {previous_app.surname}
🆔 {previous_app.national_id}
🏢 {previous_app.employer_name}
🏦 {previous_app.bank} - {previous_app.account_number}

✅ All information will be reused.

Ready to choose your product?
"""
        
        buttons = [
            {"id": "proceed_quick", "title": "✅ Proceed"},
            {"id": "update_info", "title": "✏️ Update Info"},
            {"id": "cancel", "title": "❌ Cancel"}
        ]
        
        self.whatsapp.send_interactive_buttons(
            phone_number,
            summary,
            buttons,
            header_text=f"Application: {reference}",
            footer_text="Your previous details will be used"
        )
        
        return {'success': True, 'message': 'Quick application started', 'next_step': 'PRODUCT_SELECTION'}
    
    def start_full_application(self, phone_number: str, state: ConversationState) -> Dict:
        """Full application for first-time users"""
        reference = WhatsAppApplication.generate_reference()
        
        state.application_data = {
            'reference': reference,
            'phone_number': phone_number,
            'quick_application': False
        }
        state.current_step = 'TITLE'
        state.retry_count = 0
        state.save()
        
        self.whatsapp.send_text_message(
            phone_number,
            APPLICATION_STARTED.format(reference=reference)
        )
        
        # Send first question
        self.send_step_prompt(phone_number, state, 'TITLE')
        
        return {'success': True, 'message': 'Full application started', 'next_step': 'TITLE'}
    
    def show_application_history(self, phone_number: str, state: ConversationState) -> Dict:
        """Show user's application history"""
        try:
            user = UserProfile.objects.get(phone_number=phone_number)
        except UserProfile.DoesNotExist:
            self.whatsapp.send_text_message(
                phone_number,
                "⚠️ Please login first.\n\nType 'login' to access your account."
            )
            return {'success': False, 'message': 'Not logged in', 'next_step': 'MENU'}
        
        applications = WhatsAppApplication.objects.filter(
            phone_number=phone_number
        ).order_by('-created_at')[:5]  # Last 5 applications
        
        if not applications.exists():
            self.whatsapp.send_text_message(phone_number, NO_APPLICATIONS)
            return {'success': True, 'message': 'No applications', 'next_step': 'MENU'}
        
        # Build history message
        history_msg = APPLICATION_HISTORY_HEADER
        
        for app in applications:
            status_emoji = {
                'DRAFT': '📝',
                'PENDING': '⏳',
                'APPROVED': '✅',
                'REJECTED': '❌',
                'INCOMPLETE': '⚠️'
            }.get(app.status, '📄')
            
            submitted_date = app.submitted_at.strftime('%d/%m/%Y') if app.submitted_at else 'Draft'
            product_info = app.product_name[:30] if app.product_name else 'N/A'
            
            history_msg += f"""
                            {status_emoji} *{app.reference}*
                            Product: {product_info}
                            Status: {app.get_status_display()}
                            Date: {submitted_date}
                            Installment: {str(app.monthly_installment) + '/month' if app.monthly_installment else ''}"""
        
        history_msg += "\n💡 Type the reference number to view details\n📱 Type 'new' to start new application"
        
        self.whatsapp.send_text_message(phone_number, history_msg)
        return {'success': True, 'message': 'History shown', 'next_step': 'MENU'}
    
    def handle_data_collection(
        self,
        phone_number: str,
        state: ConversationState,
        message_text: str,
        current_step: str
    ) -> Dict:
        """Handle data collection for current step"""
        
        # Special handling for PHONE step - just validate confirmation
        if current_step == 'PHONE':
            # Validate that the entered phone matches or is a confirmation
            user_input = message_text.strip().lower()
            if user_input in ['yes', 'correct', 'confirm', phone_number]:
                # Use the phone number from state
                state.application_data['phone_number'] = phone_number
                state.retry_count = 0
                state.save()
                
                # Move to next step
                next_step = self.get_next_step(current_step)
                state.current_step = next_step
                state.save()
                
                self.send_step_prompt(phone_number, state, next_step)
                return {'success': True, 'message': 'Phone confirmed', 'next_step': next_step}
            else:
                # If they entered a different number, use that
                if len(re.sub(r'\D', '', message_text)) >= 9:
                    state.application_data['phone_number'] = message_text.strip()
                    state.retry_count = 0
                    state.save()
                    
                    next_step = self.get_next_step(current_step)
                    state.current_step = next_step
                    state.save()
                    
                    self.send_step_prompt(phone_number, state, next_step)
                    return {'success': True, 'message': 'Phone saved', 'next_step': next_step}
        
        # Validate input
        is_valid, error_message = self.validate_input(current_step, message_text)
        
        if not is_valid:
            state.increment_retry()
            
            if state.retry_count >= MAX_RETRY_COUNT:
                self.whatsapp.send_text_message(
                    phone_number,
                    "⚠️ Too many invalid attempts. Let's start over.\n\nType 'menu' when ready."
                )
                state.reset_conversation()
                return {'success': False, 'message': 'Max retries', 'next_step': 'INITIAL'}
            
            self.whatsapp.send_text_message(
                phone_number,
                INVALID_INPUT.format(hint=error_message)
            )
            self.send_step_prompt(phone_number, state, current_step)
            return {'success': False, 'message': error_message, 'next_step': current_step}
        
        # Save data
        field_name = self.get_field_name(current_step)
        state.application_data[field_name] = message_text.strip()
        state.retry_count = 0
        state.save()
        
        # Move to next step
        next_step = self.get_next_step(current_step)
        
        if next_step == 'COMPLETED':
            return self.complete_application(phone_number, state)
        
        state.current_step = next_step
        state.save()
        
        # Send next prompt
        self.send_step_prompt(phone_number, state, next_step)
        
        return {'success': True, 'message': 'Data saved', 'next_step': next_step}
    
    def send_step_prompt(self, phone_number: str, state: ConversationState, step: str):
        """Send prompt for current step"""
        step_config = STEP_PROMPTS.get(step)
        
        if not step_config:
            logger.error(f"No prompt config for step: {step}")
            return
        
        prompt = step_config['prompt']
        prompt_type = step_config['type']
        
        # Special handling for PHONE step - show the number
        if step == 'PHONE':
            prompt = f'📱 *Confirm Phone Number*\n\nYour phone number: *{phone_number}*\n\n_Reply "yes" to confirm or enter a different number_'
        
        if prompt_type == 'product_list':
            # Send product catalog
            self.send_product_list(phone_number, state)
        
        elif prompt_type == 'tenure_list':
            # Send tenure options
            self.send_tenure_options(phone_number, state)
        
        elif prompt_type == 'confirmation':
            # Handled in handle_installment_confirmation
            pass
        
        elif prompt_type == 'list':
            # Send as interactive list
            choices = self.get_choices_for_step(step)
            if len(choices) <= 3:
                # Use buttons for 3 or fewer options
                buttons = [{"id": f"opt_{i}", "title": choice} for i, choice in enumerate(choices)]
                self.whatsapp.send_interactive_buttons(phone_number, prompt, buttons)
            else:
                # Use list for more options
                self.whatsapp.send_choice_list(phone_number, prompt, choices)
        
        elif prompt_type == 'document':
            # Document upload
            doc_type = "payslip" if "PAYSLIP" in step else "National ID"
            self.whatsapp.send_document_request(phone_number, doc_type)
        
        else:
            # Send as text
            self.whatsapp.send_text_message(phone_number, prompt)
    
    def get_choices_for_step(self, step: str) -> list:
        """Get choice options for step"""
        choice_map = {
            'TITLE': TITLES,
            'GENDER': GENDER_CHOICES,
            'MARITAL_STATUS': MARITAL_STATUS_CHOICES,
            'BANK': BANKS,
            'HOME_OWNERSHIP': OWNERSHIP_CHOICES,
            'NOK_TITLE': TITLES,
            'NOK_RELATIONSHIP': RELATIONSHIP_CHOICES,
        }
        return choice_map.get(step, [])
    
    def validate_input(self, step: str, value: str) -> Tuple[bool, str]:
        """Validate user input for step"""
        step_config = STEP_PROMPTS.get(step)
        
        if not step_config:
            return True, ""
        
        validation = step_config.get('validation')
        
        if callable(validation):
            is_valid = validation(value)
            return is_valid, VALIDATION_MESSAGES.get(step, "Invalid input")
        
        if validation == 'national_id':
            pattern = r'^\d{2}-\d{6,7}[A-Z]\d{2}$'
            is_valid = bool(re.match(pattern, value))
            return is_valid, VALIDATION_MESSAGES['IDNO']
        
        if validation == 'date':
            try:
                datetime.strptime(value, '%d/%m/%Y')
                return True, ""
            except ValueError:
                return False, VALIDATION_MESSAGES['DATE']
        
        if validation == 'email':
            if value.lower() in ['skip', 'nil', 'none']:
                return True, ""
            pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
            is_valid = bool(re.match(pattern, value))
            return is_valid, VALIDATION_MESSAGES['EMAIL']
        
        if validation == 'phone':
            is_valid = len(re.sub(r'\D', '', value)) >= 9
            return is_valid, VALIDATION_MESSAGES['PHONE']
        
        if validation == 'number':
            try:
                int(value)
                return True, ""
            except ValueError:
                return False, VALIDATION_MESSAGES['NUMBER']
        
        return True, ""
    
    def get_field_name(self, step: str) -> str:
        """Convert step to field name for database"""
        # Map step names to database field names
        field_mapping = {
            'TITLE': 'title',
            'GENDER': 'gender',
            'FORENAMES': 'forenames',
            'SURNAME': 'surname',
            'IDNO': 'national_id',
            'DOB': 'date_of_birth',
            'DEPENDENTS': 'number_of_dependents',
            'MARITAL_STATUS': 'marital_status',
            'PHONE': 'phone_number',
            'EMAIL': 'email',
            'BANK': 'bank',
            'ACCOUNT_NAME': 'account_name',
            'BRANCH': 'branch_name',
            'ACCOUNT_NO': 'account_number',
            'HOME_OWNERSHIP': 'home_ownership',
            'ADDRESS': 'address',
            'TOWN': 'town',
            'YEARS_AT_ADDRESS': 'years_at_current_address',
            'EMPLOYER_NAME': 'employer_name',
            'EMPLOYER_ADDRESS': 'employer_address',
            'EMPLOYER_PHONE': 'employer_phone',
            'PROFESSION': 'profession',
            'DATE_JOINED': 'date_joined',
            'ECNO': 'ec_number',
            'NOK_TITLE': 'nok_title',
            'NOK_FORENAMES': 'nok_forenames',
            'NOK_SURNAME': 'nok_surname',
            'NOK_RELATIONSHIP': 'nok_relationship',
            'NOK_EMPLOYER': 'nok_employer',
            'NOK_PROFESSION': 'nok_profession',
            'NOK_ID': 'nok_national_id',
            'NOK_PHONE': 'nok_phone',
            'NOK_ADDRESS': 'nok_address',
            'LOAN_PURPOSE': 'purpose_of_loan',
        }
        return field_mapping.get(step, step.lower())
    
    def get_next_step(self, current_step: str) -> str:
        """Get next step in flow"""
        flow_order = [s[0] for s in ConversationState.STEPS if s[0] not in ['INITIAL', 'MENU', 'REGISTER', 'LOGIN', 'ENQUIRY']]
        
        try:
            current_index = flow_order.index(current_step)
            if current_index + 1 < len(flow_order):
                return flow_order[current_index + 1]
            return 'COMPLETED'
        except ValueError:
            return 'COMPLETED'
    
    def handle_document_upload(
        self,
        phone_number: str,
        state: ConversationState,
        message_type: str,
        media_id: Optional[str]
    ) -> Dict:
        """Handle document upload"""
        
        if message_type not in ['image', 'document']:
            self.whatsapp.send_text_message(
                phone_number,
                "❌ Please send a document or image file."
            )
            return {'success': False, 'message': 'Invalid file type', 'next_step': state.current_step}
        
        if not media_id:
            self.whatsapp.send_text_message(
                phone_number,
                "❌ No file received. Please try again."
            )
            return {'success': False, 'message': 'No media', 'next_step': state.current_step}
        
        # Store media ID for later processing
        field_name = 'payslip_media_id' if 'PAYSLIP' in state.current_step else 'id_media_id'
        state.application_data[field_name] = media_id
        state.retry_count = 0
        state.save()
        
        # Send confirmation
        self.whatsapp.send_reaction(phone_number, media_id, "✅")
        self.whatsapp.send_text_message(
            phone_number,
            "✅ Document received! Processing..."
        )
        
        # Move to next step
        next_step = self.get_next_step(state.current_step)
        
        # If this was the last step, complete the application immediately
        if next_step == 'COMPLETED':
            logger.info(f"Last document uploaded, completing application for {phone_number}")
            return self.complete_application(phone_number, state)
        
        # Otherwise, move to next step
        state.current_step = next_step
        state.save()
        
        # If next step is also a document upload, send prompt
        if next_step.startswith('UPLOAD_'):
            self.send_step_prompt(phone_number, state, next_step)
        else:
            # For non-upload steps, send prompt immediately
            self.send_step_prompt(phone_number, state, next_step)
        
        return {'success': True, 'message': 'Document uploaded', 'next_step': next_step}
    
    def handle_product_selection(self, phone_number: str, state: ConversationState, message_text: str) -> Dict:
        """Handle product selection from static catalog"""
        message_lower = message_text.lower().strip()
        
        # Handle quick application confirmation
        if state.application_data.get('quick_application') and not state.application_data.get('quick_confirmed'):
            if 'proceed' in message_lower or 'yes' in message_lower or 'continue' in message_lower:
                state.application_data['quick_confirmed'] = True
                state.save()
                # Show product catalog
                self.send_product_list(phone_number, state)
                return {'success': True, 'message': 'Proceeding with quick app', 'next_step': 'PRODUCT_SELECTION'}
            elif 'update' in message_lower or 'edit' in message_lower or 'change' in message_lower:
                # Switch to full application
                self.whatsapp.send_text_message(
                    phone_number,
                    "✏️ Let's update your information.\n\nStarting full application..."
                )
                return self.start_full_application(phone_number, state)
            elif 'cancel' in message_lower:
                self.whatsapp.send_text_message(phone_number, "❌ Application cancelled.")
                state.current_step = 'MENU'
                state.save()
                self.send_main_menu(phone_number, state)
                return {'success': False, 'message': 'Cancelled', 'next_step': 'MENU'}
        
        # Find product by ID or name
        product = None
        product_id = None
        
        # Try to match product ID (e.g., AUD001)
        if len(message_text) >= 6:
            product = get_product_by_id(message_text.strip().upper())
            if product:
                product_id = product['id']
        
        # Try to match by name
        if not product:
            for category_data in PRODUCT_CATALOG.values():
                for p in category_data['products']:
                    if message_text.strip().lower() in p['name'].lower():
                        product = p
                        product_id = p['id']
                        break
                if product:
                    break
        
        if not product:
            state.increment_retry()
            if state.retry_count >= 3:
                self.whatsapp.send_text_message(
                    phone_number,
                    "⚠️ Too many invalid selections. Type 'menu' to start over."
                )
                state.reset_conversation()
                return {'success': False, 'message': 'Max retries', 'next_step': 'INITIAL'}
            
            self.whatsapp.send_text_message(
                phone_number,
                "❌ Product not found. Please select from the list provided."
            )
            self.send_product_list(phone_number, state)
            return {'success': False, 'message': 'Invalid product', 'next_step': 'PRODUCT_SELECTION'}
        
        # Save product selection
        state.application_data['product_id'] = product_id
        state.application_data['product_name'] = product['name']
        state.application_data['product_price'] = str(product['price'])
        state.application_data['purpose_of_loan'] = f"Purchase of {product['name']}"
        state.retry_count = 0
        state.save()
        
        # Send confirmation and move to tenure selection
        self.whatsapp.send_text_message(
            phone_number,
            f"✅ *Product Selected*\n\n"
            f"📦 {product['name']}\n"
            f"💰 Price: ${product['price']}\n\n"
            f"Next, let's choose your payment plan..."
        )
        
        # Move to tenure selection
        state.current_step = 'TENURE_SELECTION'
        state.save()
        
        self.send_tenure_options(phone_number, state)
        
        return {'success': True, 'message': 'Product selected', 'next_step': 'TENURE_SELECTION'}
    
    def handle_tenure_selection(self, phone_number: str, state: ConversationState, message_text: str) -> Dict:
        """Handle tenure selection"""
        try:
            # Extract number from message
            tenure_str = message_text.strip().split()[0]  # Get first word/number
            tenure = int(tenure_str)
            
            if tenure not in TENURE_OPTIONS:
                self.whatsapp.send_text_message(
                    phone_number,
                    f"❌ Invalid tenure. Please select from: {', '.join(map(str, TENURE_OPTIONS))} months"
                )
                self.send_tenure_options(phone_number, state)
                return {'success': False, 'message': 'Invalid tenure', 'next_step': 'TENURE_SELECTION'}
            
            # Get product and calculate installment
            product_price = float(state.application_data.get('product_price', 0))
            installment = calculate_installment(product_price, tenure, ANNUAL_INTEREST_RATE)
            
            # Save tenure and installment
            state.application_data['tenure_months'] = tenure
            state.application_data['monthly_installment'] = str(installment)
            state.save()
            
            # Move to confirmation
            state.current_step = 'INSTALLMENT_CONFIRMATION'
            state.save()
            
            # Send installment summary with confirmation
            product_name = state.application_data.get('product_name', 'Product')
            self.send_installment_summary(phone_number, state, product_name, product_price, tenure, installment)
            
            return {'success': True, 'message': 'Tenure selected', 'next_step': 'INSTALLMENT_CONFIRMATION'}
            
        except ValueError:
            self.whatsapp.send_text_message(
                phone_number,
                "❌ Please enter a valid number of months."
            )
            self.send_tenure_options(phone_number, state)
            return {'success': False, 'message': 'Invalid number', 'next_step': 'TENURE_SELECTION'}
        except Exception as e:
            logger.error(f"Error in tenure selection: {str(e)}")
            self.whatsapp.send_text_message(
                phone_number,
                "❌ An error occurred. Please try again."
            )
            return {'success': False, 'message': str(e), 'next_step': 'TENURE_SELECTION'}
    
    def handle_installment_confirmation(self, phone_number: str, state: ConversationState, message_text: str) -> Dict:
        """Handle installment confirmation or tenure change"""
        message_lower = message_text.lower().strip()
        
        # Check if user wants to change tenure
        if 'change' in message_lower or 'different' in message_lower or 'another' in message_lower:
            self.whatsapp.send_text_message(
                phone_number,
                "📅 Let's choose a different payment period..."
            )
            state.current_step = 'TENURE_SELECTION'
            state.save()
            self.send_tenure_options(phone_number, state)
            return {'success': True, 'message': 'Changing tenure', 'next_step': 'TENURE_SELECTION'}
        
        # Check if user confirms
        if 'confirm' in message_lower or 'yes' in message_lower or 'ok' in message_lower or 'proceed' in message_lower:
            # Move to document upload
            next_step = 'UPLOAD_PAYSLIP'
            state.current_step = next_step
            state.save()
            
            self.whatsapp.send_text_message(
                phone_number,
                "✅ *Payment Plan Confirmed!*\n\n"
                "Now let's upload the required documents to complete your application."
            )
            
            self.send_step_prompt(phone_number, state, next_step)
            return {'success': True, 'message': 'Confirmed', 'next_step': next_step}
        
        # If unclear, ask again
        self.whatsapp.send_text_message(
            phone_number,
            "Please reply with:\n• *Confirm* - to proceed with this plan\n• *Change* - to select a different tenure"
        )
        return {'success': False, 'message': 'Unclear response', 'next_step': 'INSTALLMENT_CONFIRMATION'}
    
    def send_product_list(self, phone_number: str, state: ConversationState):
        """Send product catalog as interactive list"""
        from .models import Product
        
        products = Product.objects.filter(is_active=True).order_by('category', 'name')
        
        if not products.exists():
            self.whatsapp.send_text_message(
                phone_number,
                "❌ No products available at the moment. Please contact support."
            )
            return
        
        # Group products by category
        sections = []
        current_category = None
        current_rows = []
        
        for product in products:
            if current_category != product.category:
                # Save previous section if exists
                if current_rows:
                    sections.append({
                        'title': dict(Product.CATEGORY_CHOICES)[current_category],
                        'rows': current_rows
                    })
                
                # Start new section
                current_category = product.category
                current_rows = []
            
            # Add product to current section (max 10 per section)
            if len(current_rows) < 10:
                current_rows.append({
                    'id': str(product.id)[:20],  # WhatsApp ID limit
                    'title': product.name[:24],  # WhatsApp title limit
                    'description': f'${product.price}'[:72]  # WhatsApp description limit
                })
        
        # Add last section
        if current_rows:
            sections.append({
                'title': dict(Product.CATEGORY_CHOICES)[current_category],
                'rows': current_rows
            })
        
        # Send interactive list
        self.whatsapp.send_interactive_list(
            phone_number,
            "🛍️ *Product Selection*\n\nBrowse our catalog and select the product you'd like to purchase on credit:",
            "📋 View Products",
            sections,
            footer_text="Scroll to see all categories"
        )
    
    def send_tenure_options(self, phone_number: str, state: ConversationState):
        """Send tenure options as buttons"""
        product_price = float(state.application_data.get('product_price', 0))
        
        # Create two sets of buttons (3 each due to WhatsApp limit)
        buttons_set1 = []
        buttons_set2 = []
        
        for i, tenure in enumerate(TENURE_OPTIONS):
            installment = round(product_price / tenure, 2)
            button = {
                'id': f'tenure_{tenure}',
                'title': f'{tenure} months'
            }
            
            if i < 3:
                buttons_set1.append(button)
            else:
                buttons_set2.append(button)
        
        # Send first set
        if buttons_set1:
            message = f"📅 *Choose Payment Period*\n\nProduct Price: ${product_price}\n\nSelect your preferred tenure:"
            self.whatsapp.send_interactive_buttons(
                phone_number,
                message,
                buttons_set1,
                footer_text="More options below ↓"
            )
        
        # Send second set if exists
        if buttons_set2:
            self.whatsapp.send_interactive_buttons(
                phone_number,
                "📅 *Additional Options*",
                buttons_set2,
                footer_text="Or type the number of months"
            )
    
    def send_installment_summary(self, phone_number: str, state: ConversationState, product, tenure: int, installment: float):
        """Send installment calculation summary"""
        total_amount = float(product.price)
        
        summary = f"""
            💰 *Payment Plan Summary*

            📦 *Product:* {product.name}
            💵 *Price:* ${product.price}

            📅 *Payment Period:* {tenure} months
            💳 *Monthly Installment:* ${installment}
            💰 *Total Amount:* ${total_amount}

            {"🎁 *Interest-Free Financing*" if ANNUAL_INTEREST_RATE == 0 else f"Interest Rate: {ANNUAL_INTEREST_RATE}%"}

            Would you like to proceed with this payment plan?
            """
                    
        buttons = [
            {'id': 'confirm_plan', 'title': '✅ Confirm'},
            {'id': 'change_tenure', 'title': '🔄 Change Tenure'}
        ]
        
        self.whatsapp.send_interactive_buttons(
            phone_number,
            summary,
            buttons,
            footer_text="You can change the tenure anytime before submitting"
        )
    
    def complete_application(self, phone_number: str, state: ConversationState) -> Dict:
        """Complete and submit application"""
        
        # Show processing message
        self.whatsapp.send_text_message(
            phone_number,
            "⏳ *Finalizing your application...*\n\nPlease wait while we process your documents."
        )
        
        # Create application record
        try:
            from .serializers import WhatsAppApplicationCreateSerializer
            
            # Log the data being submitted
            logger.info(f"Completing application for {phone_number}")
            logger.info(f"Application data: {state.application_data}")
            
            serializer = WhatsAppApplicationCreateSerializer(
                data={'conversation_state_id': state.id}
            )
            
            if serializer.is_valid():
                # Create application (this will download documents)
                application = serializer.save()
                
                # Check if documents were saved
                has_payslip = bool(application.payslip)
                has_id = bool(application.national_id_document)
                
                logger.info(f"Application created: {application.reference}")
                logger.info(f"Payslip saved: {has_payslip}, ID saved: {has_id}")
                
                # Submit the application
                application.submit()
                
                # Build completion message with document status
                doc_status = []
                if has_payslip:
                    doc_status.append("✅ Payslip uploaded")
                else:
                    doc_status.append("⚠️ Payslip missing")
                
                if has_id:
                    doc_status.append("✅ National ID uploaded")
                else:
                    doc_status.append("⚠️ National ID missing")
                
                completion_msg = APPLICATION_COMPLETED.format(reference=application.reference)
                completion_msg += f"\n\n*Documents Status:*\n" + "\n".join(doc_status)
                
                # Send completion message
                self.whatsapp.send_text_message(phone_number, completion_msg)
                
                # Reset state
                state.current_step = 'MENU'
                state.application_data = {}
                state.save()
                
                return {
                    'success': True, 
                    'message': 'Application completed',
                    'next_step': 'MENU',
                    'reference': application.reference
                }
            else:
                logger.error(f"Application validation failed: {serializer.errors}")
                # Send more specific error message
                self.whatsapp.send_text_message(
                    phone_number,
                    f"❌ Application validation error.\n\nPlease contact support with reference: {state.id}"
                )
                return {'success': False, 'message': 'Validation error', 'next_step': state.current_step}
                
        except Exception as e:
            logger.error(f"Error completing application: {str(e)}", exc_info=True)
            logger.error(f"Application data at time of error: {state.application_data}")
            self.whatsapp.send_text_message(
                phone_number,
                f"❌ An error occurred while submitting your application.\n\nError: {str(e)[:100]}\n\nPlease contact support."
            )
            return {'success': False, 'message': str(e), 'next_step': state.current_step}
    
    def check_application_status(self, phone_number: str, state: ConversationState) -> Dict:
        """Check application status"""
        applications = WhatsAppApplication.objects.filter(phone_number=phone_number).order_by('-created_at')
        
        if not applications.exists():
            self.whatsapp.send_text_message(
                phone_number,
                "📋 You don't have any applications yet.\n\nType 'new' to start an application."
            )
            return {'success': True, 'message': 'No applications', 'next_step': 'MENU'}
        
        # Show latest application status
        app = applications.first()
        status_message = f"""
            📊 *Application Status*

            Reference: *{app.reference}*
            Status: *{app.get_status_display()}*
            Submitted: {app.submitted_at.strftime('%d/%m/%Y %H:%M') if app.submitted_at else 'Draft'}

            Name: {app.forenames} {app.surname}
            Loan Purpose: {app.purpose_of_loan[:50]}...

            Type 'menu' for more options.
            """
        
        self.whatsapp.send_text_message(phone_number, status_message)
        return {'success': True, 'message': 'Status sent', 'next_step': 'MENU'}
    
    def handle_cancel(self, phone_number: str, state: ConversationState) -> Dict:
        """Handle cancellation"""
        state.reset_conversation()
        self.whatsapp.send_text_message(
            phone_number,
            "❌ Application cancelled.\n\nType 'menu' to start over."
        )
        return {'success': True, 'message': 'Cancelled', 'next_step': 'INITIAL'}
    
    def handle_back(self, phone_number: str, state: ConversationState) -> Dict:
        """Handle going back to previous step"""
        # Get previous step
        flow_order = [s[0] for s in ConversationState.STEPS]
        
        try:
            current_index = flow_order.index(state.current_step)
            if current_index > 0:
                prev_step = flow_order[current_index - 1]
                state.current_step = prev_step
                state.save()
                
                self.send_step_prompt(phone_number, state, prev_step)
                return {'success': True, 'message': 'Went back', 'next_step': prev_step}
        except ValueError:
            pass
        
        self.whatsapp.send_text_message(
            phone_number,
            "⚠️ Can't go back from here.\n\nType 'cancel' to start over."
        )
        return {'success': False, 'message': 'Cannot go back', 'next_step': state.current_step}
 
    

        """Handle going back to previous step"""
        # Get previous step
        flow_order = [s[0] for s in ConversationState.STEPS]
        
        try:
            current_index = flow_order.index(state.current_step)
            if current_index > 0:
                prev_step = flow_order[current_index - 1]
                state.current_step = prev_step
                state.save()
                
                self.send_step_prompt(phone_number, state, prev_step)
                return {'success': True, 'message': 'Went back', 'next_step': prev_step}
        except ValueError:
            pass
        
        self.whatsapp.send_text_message(
            phone_number,
            "⚠️ Can't go back from here.\n\nType 'cancel' to start over."
        )
        return {'success': False, 'message': 'Cannot go back', 'next_step': state.current_step}