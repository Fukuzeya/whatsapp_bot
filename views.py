import logging
import hashlib
import hmac
from django.conf import settings
from rest_framework import status, viewsets
from rest_framework.decorators import api_view, action, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from django.core.files.base import ContentFile

from .models import (
    ConversationState,
    WhatsAppApplication,
    WhatsAppMessage,
    UserProfile
)
from .serializers import (
    ConversationStateSerializer,
    WhatsAppApplicationSerializer,
    WhatsAppMessageSerializer,
    UserProfileSerializer,
    WebhookMessageSerializer
)
from .conversation_manager import ConversationManager
from .whatsapp_service import WhatsAppService

logger = logging.getLogger(__name__)


class WhatsAppWebhookView:
    """
    Handle WhatsApp webhook verification and incoming messages
    """
    
    @staticmethod
    @csrf_exempt
    @api_view(['GET', 'POST'])
    @permission_classes([AllowAny])
    def webhook(request):
        """
        GET: Webhook verification
        POST: Handle incoming messages
        """
        if request.method == 'GET':
            return WhatsAppWebhookView.verify_webhook(request)
        
        elif request.method == 'POST':
            return WhatsAppWebhookView.handle_webhook(request)
    
    @staticmethod
    def verify_webhook(request):
        """Verify webhook with WhatsApp"""
        mode = request.GET.get('hub.mode')
        token = request.GET.get('hub.verify_token')
        challenge = request.GET.get('hub.challenge')
        
        verify_token = getattr(settings, 'WHATSAPP_VERIFY_TOKEN', 'your_verify_token')
        
        if mode == 'subscribe' and token == verify_token:
            logger.info("Webhook verified successfully")
            return Response(int(challenge), status=status.HTTP_200_OK)
        
        logger.warning("Webhook verification failed")
        return Response('Verification failed', status=status.HTTP_403_FORBIDDEN)
    
    @staticmethod
    def handle_webhook(request):
        """Process incoming WhatsApp messages"""
        try:
            # Verify webhook signature
            if not WhatsAppWebhookView.verify_signature(request):
                logger.warning("Invalid webhook signature")
                return Response({'status': 'error', 'message': 'Invalid signature'}, 
                              status=status.HTTP_403_FORBIDDEN)
            
            # Parse webhook data
            data = request.data
            logger.info(f"Received webhook data: {data}")
            
            # Validate webhook structure
            serializer = WebhookMessageSerializer(data=data)
            if not serializer.is_valid():
                logger.error(f"Invalid webhook structure: {serializer.errors}")
                return Response({'status': 'ok'}, status=status.HTTP_200_OK)
            
            # Process entries
            for entry in data.get('entry', []):
                for change in entry.get('changes', []):
                    value = change.get('value', {})
                    
                    # Process messages
                    messages = value.get('messages', [])
                    for message in messages:
                        WhatsAppWebhookView.process_message(message, value)
                    
                    # Process statuses (delivery, read receipts)
                    statuses = value.get('statuses', [])
                    for status_update in statuses:
                        WhatsAppWebhookView.process_status_update(status_update)
            
            return Response({'status': 'ok'}, status=status.HTTP_200_OK)
            
        except Exception as e:
            logger.error(f"Error processing webhook: {str(e)}", exc_info=True)
            return Response({'status': 'ok'}, status=status.HTTP_200_OK)
    
    @staticmethod
    def verify_signature(request):
        """Verify webhook signature from WhatsApp"""
        app_secret = getattr(settings, 'WHATSAPP_APP_SECRET', None)
        
        if not app_secret:
            logger.warning("WHATSAPP_APP_SECRET not configured, skipping signature verification")
            return True
        
        signature = request.headers.get('X-Hub-Signature-256', '')
        
        if not signature:
            return False
        
        # Calculate expected signature
        expected_signature = hmac.new(
            app_secret.encode('utf-8'),
            request.body,
            hashlib.sha256
        ).hexdigest()
        
        expected_signature = f"sha256={expected_signature}"
        
        return hmac.compare_digest(signature, expected_signature)
    
    @staticmethod
    def process_message(message: dict, value: dict):
        """Process individual message"""
        try:
            phone_number = message.get('from')
            message_id = message.get('id')
            timestamp = message.get('timestamp')
            message_type = message.get('type')
            
            logger.info(f"Processing message from {phone_number}: type={message_type}")
            
            # Log message
            WhatsAppMessage.objects.create(
                whatsapp_message_id=message_id,
                phone_number=phone_number,
                direction='INCOMING',
                message_type=message_type.upper(),
                content=message
            )
            
            # Mark as read
            whatsapp_service = WhatsAppService()
            whatsapp_service.mark_as_read(message_id)
            
            # Extract message content
            message_text = None
            media_id = None
            
            if message_type == 'text':
                message_text = message.get('text', {}).get('body', '')
            
            elif message_type == 'interactive':
                interactive = message.get('interactive', {})
                if interactive.get('type') == 'button_reply':
                    button_reply = interactive.get('button_reply', {})
                    message_text = button_reply.get('title', '')
                elif interactive.get('type') == 'list_reply':
                    list_reply = interactive.get('list_reply', {})
                    message_text = list_reply.get('title', '')
            
            elif message_type in ['image', 'document', 'video']:
                media_data = message.get(message_type, {})
                media_id = media_data.get('id')
                caption = media_data.get('caption', '')
                message_text = caption if caption else f"[{message_type} uploaded]"
            
            elif message_type == 'button':
                payload = message.get('button', {}).get('payload', '')
                text = message.get('button', {}).get('text', '')
                message_text = text or payload
            
            else:
                logger.warning(f"Unsupported message type: {message_type}")
                whatsapp_service.send_text_message(
                    phone_number,
                    "❌ Sorry, this message type is not supported."
                )
                return
            
            # Process with conversation manager
            conversation_manager = ConversationManager()
            result = conversation_manager.process_message(
                phone_number=phone_number,
                message_text=message_text or '',
                message_type=message_type,
                media_id=media_id
            )
            
            logger.info(f"Message processed: {result}")
            
        except Exception as e:
            logger.error(f"Error processing message: {str(e)}", exc_info=True)
    
    @staticmethod
    def process_status_update(status_update: dict):
        """Process message status updates"""
        try:
            message_id = status_update.get('id')
            status_value = status_update.get('status')
            
            # Update message status in database
            WhatsAppMessage.objects.filter(
                whatsapp_message_id=message_id
            ).update(status=status_value)
            
            logger.info(f"Updated message {message_id} status to {status_value}")
            
        except Exception as e:
            logger.error(f"Error processing status update: {str(e)}")


@method_decorator(csrf_exempt, name='dispatch')
class WhatsAppApplicationViewSet(viewsets.ModelViewSet):
    """ViewSet for managing WhatsApp applications"""
    
    queryset = WhatsAppApplication.objects.all()
    serializer_class = WhatsAppApplicationSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """Filter applications by phone number for regular users"""
        queryset = super().get_queryset()
        
        # If staff/admin, return all
        if self.request.user.is_staff:
            return queryset
        
        # Filter by phone number from query params
        phone_number = self.request.query_params.get('phone_number')
        if phone_number:
            return queryset.filter(phone_number=phone_number)
        
        return queryset
    
    @action(detail=False, methods=['get'])
    def by_reference(self, request):
        """Get application by reference number"""
        reference = request.query_params.get('reference')
        
        if not reference:
            return Response(
                {'error': 'Reference number required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            application = self.queryset.get(reference=reference)
            serializer = self.get_serializer(application)
            return Response(serializer.data)
        except WhatsAppApplication.DoesNotExist:
            return Response(
                {'error': 'Application not found'},
                status=status.HTTP_404_NOT_FOUND
            )
    
    @action(detail=True, methods=['post'])
    def approve(self, request, pk=None):
        """Approve application"""
        application = self.get_object()
        application.status = 'APPROVED'
        application.save()
        
        # Send WhatsApp notification
        whatsapp_service = WhatsAppService()
        whatsapp_service.send_text_message(
            application.phone_number,
            f"🎉 Congratulations!\n\nYour loan application ({application.reference}) has been APPROVED!\n\nWe'll contact you shortly with next steps."
        )
        
        serializer = self.get_serializer(application)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def reject(self, request, pk=None):
        """Reject application"""
        application = self.get_object()
        application.status = 'REJECTED'
        application.save()
        
        reason = request.data.get('reason', 'Did not meet requirements')
        
        # Send WhatsApp notification
        whatsapp_service = WhatsAppService()
        whatsapp_service.send_text_message(
            application.phone_number,
            f"❌ Application Update\n\nYour loan application ({application.reference}) was not approved.\n\nReason: {reason}\n\nYou may apply again after addressing the issues."
        )
        
        serializer = self.get_serializer(application)
        return Response(serializer.data)


class ConversationStateViewSet(viewsets.ModelViewSet):
    """ViewSet for managing conversation states"""
    
    queryset = ConversationState.objects.all()
    serializer_class = ConversationStateSerializer
    permission_classes = [IsAuthenticated]
    
    @action(detail=False, methods=['get'])
    def by_phone(self, request):
        """Get conversation state by phone number"""
        phone_number = request.query_params.get('phone_number')
        
        if not phone_number:
            return Response(
                {'error': 'Phone number required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            state = self.queryset.get(phone_number=phone_number)
            serializer = self.get_serializer(state)
            return Response(serializer.data)
        except ConversationState.DoesNotExist:
            return Response(
                {'error': 'Conversation state not found'},
                status=status.HTTP_404_NOT_FOUND
            )
    
    @action(detail=True, methods=['post'])
    def reset(self, request, pk=None):
        """Reset conversation state"""
        state = self.get_object()
        state.reset_conversation()
        serializer = self.get_serializer(state)
        return Response(serializer.data)


class UserProfileViewSet(viewsets.ModelViewSet):
    """ViewSet for managing user profiles"""
    
    queryset = UserProfile.objects.all()
    serializer_class = UserProfileSerializer
    permission_classes = [IsAuthenticated]
    
    @action(detail=False, methods=['get'])
    def by_phone(self, request):
        """Get user profile by phone number"""
        phone_number = request.query_params.get('phone_number')
        
        if not phone_number:
            return Response(
                {'error': 'Phone number required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            profile = self.queryset.get(phone_number=phone_number)
            serializer = self.get_serializer(profile)
            return Response(serializer.data)
        except UserProfile.DoesNotExist:
            return Response(
                {'error': 'User profile not found'},
                status=status.HTTP_404_NOT_FOUND
            )


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def send_broadcast_message(request):
    """Send broadcast message to all users"""
    message_text = request.data.get('message')
    
    if not message_text:
        return Response(
            {'error': 'Message text required'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    # Get all active users
    users = UserProfile.objects.filter(is_active=True)
    
    whatsapp_service = WhatsAppService()
    sent_count = 0
    failed_count = 0
    
    for user in users:
        try:
            result = whatsapp_service.send_text_message(user.phone_number, message_text)
            if result:
                sent_count += 1
            else:
                failed_count += 1
        except Exception as e:
            logger.error(f"Error sending broadcast to {user.phone_number}: {str(e)}")
            failed_count += 1
    
    return Response({
        'status': 'success',
        'sent': sent_count,
        'failed': failed_count,
        'total': users.count()
    })