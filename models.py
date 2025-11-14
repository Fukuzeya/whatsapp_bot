from django.db import models
from django.core.validators import RegexValidator, MinValueValidator, MaxValueValidator
from django.utils import timezone
import uuid


class Product(models.Model):
    """Product catalog for loan applications"""
    
    CATEGORY_CHOICES = [
        ('ELECTRONICS', 'Electronics'),
        ('APPLIANCES', 'Home Appliances'),
        ('SOLAR', 'Solar & Power'),
        ('PERSONAL_CARE', 'Personal Care'),
        ('AUDIO', 'Audio Equipment'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200, unique=True)
    category = models.CharField(max_length=50, choices=CATEGORY_CHOICES)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    description = models.TextField(blank=True, null=True)
    is_active = models.BooleanField(default=True)
    image_url = models.URLField(blank=True, null=True)
    stock_quantity = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'products'
        ordering = ['category', 'name']
        indexes = [
            models.Index(fields=['is_active', 'category']),
            models.Index(fields=['name']),
        ]
    
    def __str__(self):
        return f"{self.name} - ${self.price}"
    
    def calculate_installment(self, tenure_months: int, interest_rate: float = 0.0) -> float:
        """
        Calculate monthly installment
        
        Args:
            tenure_months: Loan tenure in months
            interest_rate: Annual interest rate (default 0% for interest-free)
        
        Returns:
            Monthly installment amount
        """
        if tenure_months <= 0:
            return float(self.price)
        
        total_amount = float(self.price)
        
        # Apply interest if any
        if interest_rate > 0:
            total_amount = float(self.price) * (1 + (interest_rate * tenure_months / 12))
        
        return round(total_amount / tenure_months, 2)


class ConversationState(models.Model):
    """Tracks user conversation state and progress"""
    
    STEPS = [
        ('INITIAL', 'Initial'),
        ('MENU', 'Main Menu'),
        ('REGISTER', 'Registration'),
        ('LOGIN', 'Login'),
        ('ENQUIRY', 'General Enquiry'),
        
        # Personal Information Steps
        ('TITLE', 'Title'),
        ('GENDER', 'Gender'),
        ('FORENAMES', 'Forenames'),
        ('SURNAME', 'Surname'),
        ('IDNO', 'National ID'),
        ('DOB', 'Date of Birth'),
        ('DEPENDENTS', 'Number of Dependents'),
        ('MARITAL_STATUS', 'Marital Status'),
        ('PHONE', 'Phone Number'),
        ('EMAIL', 'Email'),
        
        # Bank Information
        ('BANK', 'Bank'),
        ('ACCOUNT_NAME', 'Account Name'),
        ('BRANCH', 'Branch Name'),
        ('ACCOUNT_NO', 'Account Number'),
        
        # Address
        ('HOME_OWNERSHIP', 'Home Ownership'),
        ('ADDRESS', 'Address'),
        ('TOWN', 'Town'),
        ('YEARS_AT_ADDRESS', 'Years at Address'),
        
        # Employment
        ('EMPLOYER_NAME', 'Employer Name'),
        ('EMPLOYER_ADDRESS', 'Employer Address'),
        ('EMPLOYER_PHONE', 'Employer Phone'),
        ('PROFESSION', 'Profession'),
        ('DATE_JOINED', 'Date Joined'),
        ('ECNO', 'EC Number'),
        
        # Next of Kin
        ('NOK_TITLE', 'Next of Kin Title'),
        ('NOK_FORENAMES', 'Next of Kin Forenames'),
        ('NOK_SURNAME', 'Next of Kin Surname'),
        ('NOK_RELATIONSHIP', 'Relationship'),
        ('NOK_EMPLOYER', 'Next of Kin Employer'),
        ('NOK_PROFESSION', 'Next of Kin Profession'),
        ('NOK_ID', 'Next of Kin ID'),
        ('NOK_PHONE', 'Next of Kin Phone'),
        ('NOK_ADDRESS', 'Next of Kin Address'),
        
        # Loan Information - NEW FLOW
        ('PRODUCT_SELECTION', 'Product Selection'),
        ('TENURE_SELECTION', 'Tenure Selection'),
        ('INSTALLMENT_CONFIRMATION', 'Installment Confirmation'),
        
        # Documents
        ('UPLOAD_PAYSLIP', 'Upload Payslip'),
        ('UPLOAD_ID', 'Upload National ID'),
        
        ('REVIEW', 'Review Application'),
        ('COMPLETED', 'Completed'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    phone_number = models.CharField(max_length=20, unique=True, db_index=True)
    current_step = models.CharField(max_length=50, choices=STEPS, default='INITIAL')
    application_data = models.JSONField(default=dict)
    retry_count = models.IntegerField(default=0)
    last_message = models.TextField(blank=True, null=True)
    is_active = models.BooleanField(default=True)
    session_id = models.CharField(max_length=100, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'conversation_states'
        ordering = ['-updated_at']
        indexes = [
            models.Index(fields=['phone_number', 'is_active']),
            models.Index(fields=['current_step']),
        ]
    
    def __str__(self):
        return f"{self.phone_number} - {self.current_step}"
    
    def reset_conversation(self):
        """Reset conversation to initial state"""
        self.current_step = 'INITIAL'
        self.application_data = {}
        self.retry_count = 0
        self.save()
    
    def increment_retry(self):
        """Increment retry count"""
        self.retry_count += 1
        self.save()
        return self.retry_count


class WhatsAppApplication(models.Model):
    """Main application model"""
    
    STATUS_CHOICES = [
        ('DRAFT', 'Draft'),
        ('PENDING', 'Pending Review'),
        ('APPROVED', 'Approved'),
        ('REJECTED', 'Rejected'),
        ('INCOMPLETE', 'Incomplete'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    reference = models.CharField(max_length=30, unique=True, db_index=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='DRAFT')
    
    # Personal Information
    title = models.CharField(max_length=10)
    gender = models.CharField(max_length=10)
    forenames = models.CharField(max_length=100)
    surname = models.CharField(max_length=100)
    national_id = models.CharField(
        max_length=15,
        validators=[RegexValidator(r'^\d{2}-\d{6,7}[A-Z]\d{2}$', 'Invalid ID format')]
    )
    date_of_birth = models.DateField()
    number_of_dependents = models.IntegerField(
        default=0,
        validators=[MinValueValidator(0), MaxValueValidator(20)]
    )
    marital_status = models.CharField(max_length=40)
    phone_number = models.CharField(max_length=20)
    email = models.EmailField(max_length=100, blank=True, null=True)
    
    # Bank Information
    bank = models.CharField(max_length=50)
    account_name = models.CharField(max_length=100)
    branch_name = models.CharField(max_length=100)
    account_number = models.CharField(max_length=50)
    
    # Address
    home_ownership = models.CharField(max_length=30)
    address = models.TextField()
    town = models.CharField(max_length=50)
    years_at_current_address = models.CharField(max_length=15)
    
    # Employment Details
    employer_name = models.CharField(max_length=100)
    employer_address = models.CharField(max_length=200, blank=True, null=True)
    employer_phone = models.CharField(max_length=20, blank=True, null=True)
    profession = models.CharField(max_length=100)
    date_joined = models.DateField()
    ec_number = models.CharField(max_length=20)
    
    # Next Of Kin Details
    next_of_kin_title = models.CharField(max_length=10)
    next_of_kin_forenames = models.CharField(max_length=50)
    next_of_kin_surname = models.CharField(max_length=50)
    next_of_kin_relationship = models.CharField(max_length=50)
    next_of_kin_employer = models.CharField(max_length=100)
    next_of_kin_profession = models.CharField(max_length=50)
    next_of_kin_national_id = models.CharField(max_length=15)
    next_of_kin_phone = models.CharField(max_length=20)
    next_of_kin_address = models.TextField()
    
    # Loan Information (using static catalog, FK optional)
    product = models.ForeignKey(
        'Product',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='applications',
        help_text="Optional: Links to Product model if using database products"
    )
    product_name = models.CharField(max_length=200)  # Primary product identifier
    product_price = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    tenure_months = models.IntegerField(
        default=6,
        validators=[MinValueValidator(1), MaxValueValidator(60)]
    )
    monthly_installment = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    purpose_of_loan = models.TextField()
    payslip = models.FileField(upload_to='applications/%Y/%m/payslips/', blank=True, null=True)
    national_id_document = models.FileField(upload_to='applications/%Y/%m/ids/', blank=True, null=True)
    
    # Metadata
    conversation_state = models.ForeignKey(
        ConversationState,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='applications'
    )
    submitted_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'whatsapp_applications'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['reference']),
            models.Index(fields=['phone_number']),
            models.Index(fields=['status', 'created_at']),
        ]
    
    def __str__(self):
        return f"{self.reference} - {self.forenames} {self.surname}"
    
    def save(self, *args, **kwargs):
        if not self.reference:
            self.reference = self.generate_reference()
        super().save(*args, **kwargs)
    
    @staticmethod
    def generate_reference():
        """Generate unique reference number"""
        prefix = "APP"
        timestamp = timezone.now().strftime('%Y%m%d%H%M%S')
        random_str = str(uuid.uuid4())[:6].upper()
        return f"{prefix}{timestamp}{random_str}"
    
    def submit(self):
        """Mark application as submitted"""
        self.status = 'PENDING'
        self.submitted_at = timezone.now()
        self.save()


class WhatsAppMessage(models.Model):
    """Log all WhatsApp messages"""
    
    MESSAGE_TYPES = [
        ('TEXT', 'Text'),
        ('IMAGE', 'Image'),
        ('DOCUMENT', 'Document'),
        ('INTERACTIVE', 'Interactive'),
        ('BUTTON', 'Button'),
        ('LIST', 'List'),
    ]
    
    DIRECTIONS = [
        ('INCOMING', 'Incoming'),
        ('OUTGOING', 'Outgoing'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    whatsapp_message_id = models.CharField(max_length=100, unique=True, null=True, blank=True)
    phone_number = models.CharField(max_length=20, db_index=True)
    direction = models.CharField(max_length=10, choices=DIRECTIONS)
    message_type = models.CharField(max_length=20, choices=MESSAGE_TYPES)
    content = models.JSONField()
    conversation_state = models.ForeignKey(
        ConversationState,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='messages'
    )
    status = models.CharField(max_length=20, blank=True, null=True)
    error_message = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'whatsapp_messages'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['phone_number', 'created_at']),
            models.Index(fields=['direction', 'created_at']),
        ]
    
    def __str__(self):
        return f"{self.direction} - {self.phone_number} - {self.message_type}"


class UserProfile(models.Model):
    """Store user profiles for login/register functionality"""
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    phone_number = models.CharField(max_length=20, unique=True, db_index=True)
    name = models.CharField(max_length=200)
    email = models.EmailField(blank=True, null=True)
    national_id = models.CharField(max_length=15, unique=True)
    is_active = models.BooleanField(default=True)
    registered_at = models.DateTimeField(auto_now_add=True)
    last_login = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        db_table = 'user_profiles'
        ordering = ['-registered_at']
    
    def __str__(self):
        return f"{self.name} - {self.phone_number}"
    
    def update_last_login(self):
        """Update last login timestamp"""
        self.last_login = timezone.now()
        self.save()