"""
WhatsApp Bot Constants and Configuration
"""

# User Options
TITLES = ['Mr', 'Mrs', 'Miss', 'Dr', 'Prof']
GENDER_CHOICES = ['Male', 'Female']
MARITAL_STATUS_CHOICES = ['Single', 'Married', 'Divorced', 'Widowed']
OWNERSHIP_CHOICES = ['Owned', 'Rented', 'Family Property', 'Company Provided']
BANKS = ['CBZ', 'FBC', 'NMB', 'CABS', 'STEWARD', 'ECOBANK', 'STANBIC']

# Relationship Options
RELATIONSHIP_CHOICES = [
    'Spouse', 'Parent', 'Sibling', 'Child', 
    'Friend', 'Colleague', 'Other'
]

# Loan Tenure Options (in months)
TENURE_OPTIONS = [3, 6, 9, 12, 18, 24]

# Interest Rate (set to 0 for interest-free, or adjust as needed)
ANNUAL_INTEREST_RATE = 0.0  # 0% interest-free

# STATIC PRODUCT CATALOG
PRODUCT_CATALOG = {
    'AUDIO': {
        'name': '🔊 Audio Equipment',
        'products': [
            {'id': 'AUD001', 'name': 'HOXEN SPEAKER SMALL L1224', 'price': 45.00},
            {'id': 'AUD002', 'name': 'GOODBASS LP V76 SPEAKER', 'price': 65.00},
            {'id': 'AUD003', 'name': 'KUDDO SOUND BAR 2 PIECE B601', 'price': 85.00},
            {'id': 'AUD004', 'name': '3 IN 1 HOMETHEARTHER', 'price': 120.00},
            {'id': 'AUD005', 'name': 'KUDDO SOUND TOWER KD21201', 'price': 150.00},
            {'id': 'AUD006', 'name': 'PARTYBOX SPEAKER', 'price': 180.00},
            {'id': 'AUD007', 'name': 'SOONBOX SPEAKER', 'price': 95.00},
        ]
    },
    'ELECTRONICS': {
        'name': '⚡ Electronics & Power',
        'products': [
            {'id': 'ELE001', 'name': '300 WATTS POWERSTATION KUDDO', 'price': 120.00},
            {'id': 'ELE002', 'name': 'KUDDO FIRE BOX SMALL KD8819', 'price': 55.00},
            {'id': 'ELE003', 'name': 'KUDDO FIRE BOX BIG KD21229', 'price': 95.00},
            {'id': 'ELE004', 'name': 'GD C88', 'price': 35.00},
            {'id': 'ELE005', 'name': '30000mAH POWERBANK', 'price': 40.00},
            {'id': 'ELE006', 'name': '20000mAH POWERBANK', 'price': 28.00},
        ]
    },
    'SOLAR': {
        'name': '☀️ Solar & Power Solutions',
        'products': [
            {'id': 'SOL001', 'name': 'SOLAR HOME LIGHT K037T2', 'price': 45.00},
            {'id': 'SOL002', 'name': '24 AH LITHIUM', 'price': 85.00},
            {'id': 'SOL003', 'name': '50 AH LITHIUM BIG', 'price': 180.00},
            {'id': 'SOL004', 'name': '100 AH 12 VOLTS WITHOUT SWITCH KUDDO', 'price': 250.00},
            {'id': 'SOL005', 'name': 'SOLAR HOME LIGHT PS K017', 'price': 38.00},
            {'id': 'SOL006', 'name': 'SOLAR HOME LIGHT RED K062', 'price': 42.00},
            {'id': 'SOL007', 'name': 'SOLAR HOME LIGHT K034AT2 WITH FM RADIO', 'price': 52.00},
        ]
    },
    'APPLIANCES': {
        'name': '🏠 Home Appliances',
        'products': [
            {'id': 'APP001', 'name': 'STEAM IRON', 'price': 25.00},
            {'id': 'APP002', 'name': '100L UPRIGHT AC KUDDO', 'price': 280.00},
            {'id': 'APP003', 'name': 'CARBON FREE', 'price': 18.00},
        ]
    },
    'PERSONAL_CARE': {
        'name': '💇 Personal Care',
        'products': [
            {'id': 'PER001', 'name': 'HAIR CLIPPER V9608', 'price': 22.00},
            {'id': 'PER002', 'name': 'HAIR CLIPPER V2005', 'price': 24.00},
            {'id': 'PER003', 'name': 'HAIR CLIPPER V2011', 'price': 26.00},
            {'id': 'PER004', 'name': 'HAIR CLIPPER V2030', 'price': 28.00},
        ]
    }
}

def get_product_by_id(product_id: str):
    """Get product details by ID"""
    for category_data in PRODUCT_CATALOG.values():
        for product in category_data['products']:
            if product['id'] == product_id:
                return product
    return None

def calculate_installment(price: float, tenure_months: int, interest_rate: float = ANNUAL_INTEREST_RATE) -> float:
    """Calculate monthly installment"""
    if tenure_months <= 0:
        return price
    
    total_amount = price
    if interest_rate > 0:
        total_amount = price * (1 + (interest_rate * tenure_months / 12))
    
    return round(total_amount / tenure_months, 2)

# Main Menu Options
MAIN_MENU_OPTIONS = {
    'NEW_APPLICATION': '📝 New Application',
    'LOGIN': '🔐 Login',
    'REGISTER': '📋 Register',
    'ENQUIRY': '❓ General Enquiry',
    'CHECK_STATUS': '📊 Check Application Status',
    'HELP': '💁 Help & Support'
}

# Message Templates
WELCOME_MESSAGE = """
🏦 *Welcome to Twilight Financial Services* 🏦

Your trusted partner for quick and easy loans!

Please select an option below:
"""

DATA_PROTECTION_NOTICE = """
🔒 *Data Protection & Privacy Notice*

We value your privacy and are committed to protecting your personal information.

*What we collect:*
• Personal details (Name, ID, Contact)
• Employment information
• Banking details
• Documents (Payslip, ID copy)

*How we use it:*
• Process applications
• Credit assessment
• Communication about your application

*Your rights:*
• Access your data anytime
• Request corrections
• Delete your account

*Security:*
• End-to-end encrypted storage
• Secure document handling
• GDPR compliant

By proceeding, you consent to our data processing practices.

Type 'agree' to continue or 'privacy' for full policy.
"""

REGISTRATION_SUCCESS = """
✅ *Registration Successful!*

Welcome {name}! Your account has been created.

You can now:
• Apply for loans instantly
• Track application status
• Manage your profile

Type 'menu' anytime to see options.
"""

LOGIN_SUCCESS = """
✅ *Welcome Back, {name}!*

Last login: {last_login}

What would you like to do today?
"""

QUICK_APPLICATION_INTRO = """
🚀 *Quick Application*

Great news! We already have your details from your previous application.

We just need to know:
• Which product you want
• Your preferred payment period

Let's get started! 👇
"""

APPLICATION_STARTED = """
📝 *New Loan Application Started*

Reference: *{reference}*

I'll guide you through the process step by step.

Commands you can use:
• 'back' - Go to previous step
• 'cancel' - Cancel application
• 'help' - Get help

Let's begin! 👇
"""

APPLICATION_COMPLETED = """
✅ *Application Submitted Successfully!*

Reference Number: *{reference}*

Thank you for your application!

📋 *Next Steps:*
• Review: 24-48 hours
• Updates via WhatsApp
• Track status anytime

📱 *Quick Commands:*
• Type 'status' to check progress
• Type 'menu' for more options

We'll notify you as soon as we have an update!
"""

APPLICATION_HISTORY_HEADER = """
📊 *Your Applications*

Here's a summary of your loan applications:
"""

NO_APPLICATIONS = """
📋 *No Applications Yet*

You haven't submitted any applications.

Ready to apply? Let's get started!

Type 'new' to begin your first application.
"""

PROFILE_INFO = """
👤 *Your Profile*

*Personal Details:*
Name: {name}
National ID: {national_id}
Phone: {phone}
Email: {email}

*Options:*
• Type 'edit' to update your profile
• Type 'applications' to see your history
• Type 'new' to start new application
"""

INVALID_INPUT = """
❌ Invalid input. Please try again.

{hint}
"""

SESSION_TIMEOUT = """
⏱️ Your session has timed out due to inactivity.

Type 'menu' to start a new session.
"""

ERROR_MESSAGE = """
⚠️ Something went wrong. Please try again.

If the problem persists, contact support.
"""

# Validation Messages
VALIDATION_MESSAGES = {
    'IDNO': 'Please enter a valid National ID (Format: XX-XXXXXXX-X-XX)',
    'DOB': 'Please enter date in format: DD/MM/YYYY (e.g., 15/03/1990)',
    'EMAIL': 'Please enter a valid email address',
    'PHONE': 'Please enter a valid phone number',
    'NUMBER': 'Please enter a valid number',
    'ACCOUNT_NO': 'Please enter your bank account number',
    'ECNO': 'Please enter your EC number',
    'DATE': 'Please enter date in format: DD/MM/YYYY'
}

# Help Messages
HELP_MESSAGES = {
    'GENERAL': """
📚 *Help & Support*

*Commands:*
• menu - Show main menu
• back - Go to previous step
• cancel - Cancel current application
• status - Check application status
• help - Show this help message

*Need more help?*
Contact us at: support@quickloan.com
Phone: +263 XX XXX XXXX
""",
    
    'APPLICATION': """
📝 *Application Help*

*Required Documents:*
• Latest Payslip
• National ID (both sides)

*Tips:*
• Have your documents ready
• Ensure photos are clear
• Double-check all information

*Questions?*
Reply with 'help' anytime during the process.
"""
}

# Conversation Flow Steps with prompts
STEP_PROMPTS = {
    'TITLE': {
        'prompt': '👤 Please select your title:',
        'type': 'list',
        'validation': lambda x: x in TITLES
    },
    'GENDER': {
        'prompt': '⚧️ Please select your gender:',
        'type': 'list',
        'validation': lambda x: x in GENDER_CHOICES
    },
    'FORENAMES': {
        'prompt': '📝 Please enter your first name(s):',
        'type': 'text',
        'validation': lambda x: len(x.strip()) >= 2
    },
    'SURNAME': {
        'prompt': '📝 Please enter your surname:',
        'type': 'text',
        'validation': lambda x: len(x.strip()) >= 2
    },
    'IDNO': {
        'prompt': '🆔 Please enter your National ID number:\n\n_Format: XX-XXXXXXX-X-XX_',
        'type': 'text',
        'validation': 'national_id'
    },
    'DOB': {
        'prompt': '📅 Please enter your date of birth:\n\n_Format: DD/MM/YYYY (e.g., 15/03/1990)_',
        'type': 'text',
        'validation': 'date'
    },
    'DEPENDENTS': {
        'prompt': '👨‍👩‍👧‍👦 How many dependents do you have?\n\n_Enter a number (0 if none)_',
        'type': 'text',
        'validation': 'number'
    },
    'MARITAL_STATUS': {
        'prompt': '💑 Please select your marital status:',
        'type': 'list',
        'validation': lambda x: x in MARITAL_STATUS_CHOICES
    },
    'PHONE': {
        'prompt': '📱 Please confirm your phone number:\n\n_Reply "yes" to confirm or enter correct number_',
        'type': 'text',
        'validation': 'phone'
    },
    'EMAIL': {
        'prompt': '📧 Please enter your email address:\n\n_Type "skip" if you don\'t have one_',
        'type': 'text',
        'validation': 'email'
    },
    'BANK': {
        'prompt': '🏦 Please select your bank:',
        'type': 'list',
        'validation': lambda x: x in BANKS
    },
    'ACCOUNT_NAME': {
        'prompt': '👤 Please enter the account holder name:',
        'type': 'text',
        'validation': lambda x: len(x.strip()) >= 2
    },
    'BRANCH': {
        'prompt': '🏢 Please enter your bank branch name:',
        'type': 'text',
        'validation': lambda x: len(x.strip()) >= 2
    },
    'ACCOUNT_NO': {
        'prompt': '💳 Please enter your bank account number:',
        'type': 'text',
        'validation': lambda x: len(x.strip()) >= 4
    },
    'HOME_OWNERSHIP': {
        'prompt': '🏠 What is your home ownership status?',
        'type': 'list',
        'validation': lambda x: x in OWNERSHIP_CHOICES
    },
    'ADDRESS': {
        'prompt': '🏘️ Please enter your residential address:',
        'type': 'text',
        'validation': lambda x: len(x.strip()) >= 5
    },
    'TOWN': {
        'prompt': '🌆 Please enter your town/city:',
        'type': 'text',
        'validation': lambda x: len(x.strip()) >= 2
    },
    'YEARS_AT_ADDRESS': {
        'prompt': '📆 How many years have you lived at this address?\n\n_Enter number of years_',
        'type': 'text',
        'validation': 'number'
    },
    'EMPLOYER_NAME': {
        'prompt': '🏢 Please enter your employer\'s name:',
        'type': 'text',
        'validation': lambda x: len(x.strip()) >= 2
    },
    'EMPLOYER_ADDRESS': {
        'prompt': '🏢 Please enter your employer\'s address:',
        'type': 'text',
        'validation': lambda x: len(x.strip()) >= 5
    },
    'EMPLOYER_PHONE': {
        'prompt': '📞 Please enter your employer\'s phone number:',
        'type': 'text',
        'validation': 'phone'
    },
    'PROFESSION': {
        'prompt': '💼 Please enter your profession/job title:',
        'type': 'text',
        'validation': lambda x: len(x.strip()) >= 2
    },
    'DATE_JOINED': {
        'prompt': '📅 When did you join your current employer?\n\n_Format: DD/MM/YYYY_',
        'type': 'text',
        'validation': 'date'
    },
    'ECNO': {
        'prompt': '🆔 Please enter your EC Number:',
        'type': 'text',
        'validation': lambda x: len(x.strip()) >= 2
    },
    'NOK_TITLE': {
        'prompt': '👤 Next of Kin - Please select their title:',
        'type': 'list',
        'validation': lambda x: x in TITLES
    },
    'NOK_FORENAMES': {
        'prompt': '📝 Next of Kin - Please enter their first name(s):',
        'type': 'text',
        'validation': lambda x: len(x.strip()) >= 2
    },
    'NOK_SURNAME': {
        'prompt': '📝 Next of Kin - Please enter their surname:',
        'type': 'text',
        'validation': lambda x: len(x.strip()) >= 2
    },
    'NOK_RELATIONSHIP': {
        'prompt': '👨‍👩‍👧 What is your relationship with next of kin?',
        'type': 'list',
        'validation': lambda x: x in RELATIONSHIP_CHOICES
    },
    'NOK_EMPLOYER': {
        'prompt': '🏢 Next of Kin - Please enter their employer:',
        'type': 'text',
        'validation': lambda x: len(x.strip()) >= 2
    },
    'NOK_PROFESSION': {
        'prompt': '💼 Next of Kin - Please enter their profession:',
        'type': 'text',
        'validation': lambda x: len(x.strip()) >= 2
    },
    'NOK_ID': {
        'prompt': '🆔 Next of Kin - Please enter their National ID:',
        'type': 'text',
        'validation': 'national_id'
    },
    'NOK_PHONE': {
        'prompt': '📱 Next of Kin - Please enter their phone number:',
        'type': 'text',
        'validation': 'phone'
    },
    'NOK_ADDRESS': {
        'prompt': '🏘️ Next of Kin - Please enter their address:',
        'type': 'text',
        'validation': lambda x: len(x.strip()) >= 5
    },
    'PRODUCT_SELECTION': {
        'prompt': '🛍️ *Product Selection*\n\nPlease select the product you would like to purchase:',
        'type': 'product_list',
        'validation': 'product'
    },
    'TENURE_SELECTION': {
        'prompt': '📅 *Loan Tenure*\n\nHow many months would you like to pay for this product?\n\nSelect your preferred payment period:',
        'type': 'tenure_list',
        'validation': lambda x: x in [str(t) for t in TENURE_OPTIONS]
    },
    'INSTALLMENT_CONFIRMATION': {
        'prompt': 'confirmation',  # Dynamic based on calculation
        'type': 'confirmation',
        'validation': 'confirmation'
    },
    'UPLOAD_PAYSLIP': {
        'prompt': '📄 Please upload your latest payslip:\n\n_Send as document or image_',
        'type': 'document',
        'validation': 'file'
    },
    'UPLOAD_ID': {
        'prompt': '🆔 Please upload your National ID:\n\n_Send as document or image (both sides if possible)_',
        'type': 'document',
        'validation': 'file'
    }
}

# WhatsApp API Configuration
MAX_RETRY_COUNT = 3
SESSION_TIMEOUT_MINUTES = 30
MAX_FILE_SIZE_MB = 16
ALLOWED_FILE_TYPES = ['image/jpeg', 'image/png', 'application/pdf', 'image/jpg']

# Rate Limiting
RATE_LIMIT_MESSAGES_PER_MINUTE = 20
RATE_LIMIT_MESSAGES_PER_HOUR = 100