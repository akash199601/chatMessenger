import json
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from django.contrib.auth import get_user_model
from .models import Message, MessageStatus, UserPresence

User = get_user_model()


class ChatConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.user = self.scope["user"]
        if self.user.is_anonymous:
            await self.close()
            return
        
        self.user_group_name = f"user_{self.user.id}"
        
        # Join user group
        await self.channel_layer.group_add(
            self.user_group_name,
            self.channel_name
        )
        
        # Update user presence to online
        await self.update_user_presence('online')
        
        await self.accept()
    
    async def disconnect(self, close_code):
        # Update user presence to offline
        await self.update_user_presence('offline')
        
        # Leave user group
        await self.channel_layer.group_discard(
            self.user_group_name,
            self.channel_name
        )
    
    async def receive(self, text_data):
        text_data_json = json.loads(text_data)
        message_type = text_data_json.get('type')
        
        if message_type == 'typing':
            # Handle typing indicators
            await self.handle_typing(text_data_json)
        elif message_type == 'message_read':
            # Handle message read receipts
            await self.handle_message_read(text_data_json)
        elif message_type == 'presence_update':
            # Handle presence updates
            await self.handle_presence_update(text_data_json)
    
    async def handle_typing(self, data):
        chat_type = data.get('chat_type')  # 'private' or 'group'
        chat_id = data.get('chat_id')
        is_typing = data.get('is_typing', False)
        
        if chat_type == 'private':
            # Send typing indicator to specific user
            await self.channel_layer.group_send(
                f"user_{chat_id}",
                {
                    'type': 'typing_indicator',
                    'user_id': self.user.id,
                    'user_name': self.user.full_name,
                    'is_typing': is_typing
                }
            )
        elif chat_type == 'group':
            # Send typing indicator to group members
            from .models import GroupMember
            members = await self.get_group_members(chat_id)
            for member in members:
                if member['user_id'] != self.user.id:
                    await self.channel_layer.group_send(
                        f"user_{member['user_id']}",
                        {
                            'type': 'typing_indicator',
                            'user_id': self.user.id,
                            'user_name': self.user.full_name,
                            'is_typing': is_typing,
                            'group_id': chat_id
                        }
                    )
    
    async def handle_message_read(self, data):
        message_id = data.get('message_id')
        
        # Update message status to read
        await self.update_message_status(message_id, 'read')
        
        # Notify sender that message was read
        message = await self.get_message(message_id)
        if message and message['sender_id'] != self.user.id:
            await self.channel_layer.group_send(
                f"user_{message['sender_id']}",
                {
                    'type': 'message_read_receipt',
                    'message_id': message_id,
                    'read_by': self.user.id,
                    'read_by_name': self.user.full_name
                }
            )
    
    async def handle_presence_update(self, data):
        status = data.get('status', 'online')
        await self.update_user_presence(status)
    
    async def new_message(self, event):
        message = event['message']
        
        # Send message to WebSocket
        await self.send(text_data=json.dumps({
            'type': 'new_message',
            'message': message
        }))
    
    async def typing_indicator(self, event):
        # Send typing indicator to WebSocket
        await self.send(text_data=json.dumps({
            'type': 'typing_indicator',
            'user_id': event['user_id'],
            'user_name': event['user_name'],
            'is_typing': event['is_typing'],
            'group_id': event.get('group_id')
        }))
    
    async def message_read_receipt(self, event):
        # Send read receipt to WebSocket
        await self.send(text_data=json.dumps({
            'type': 'message_read_receipt',
            'message_id': event['message_id'],
            'read_by': event['read_by'],
            'read_by_name': event['read_by_name']
        }))
    
    async def user_status_update(self, event):
        # Send user status update to WebSocket
        await self.send(text_data=json.dumps({
            'type': 'user_status_update',
            'user_id': event['user_id'],
            'status': event['status']
        }))
    
    async def message_edited(self, event):
        message = event['message']
        
        # Send message edit notification to WebSocket
        await self.send(text_data=json.dumps({
            'type': 'message_edited',
            'message': message
        }))
    
    async def message_deleted(self, event):
        message_id = event['message_id']
        delete_type = event['delete_type']
        
        # Send message deletion notification to WebSocket
        await self.send(text_data=json.dumps({
            'type': 'message_deleted',
            'message_id': message_id,
            'delete_type': delete_type
        }))

    @database_sync_to_async
    def update_user_presence(self, status):
        from .models import UserPresence
        presence, created = UserPresence.objects.get_or_create(user=self.user)
        presence.update_status(status)
        
        # Broadcast status change to other users
        # This would be handled by a signal or separate mechanism
    
    @database_sync_to_async
    def update_message_status(self, message_id, status):
        try:
            message = Message.objects.get(id=message_id)
            MessageStatus.objects.get_or_create(
                message=message,
                user=self.user,
                defaults={'status': status}
            )
        except Message.DoesNotExist:
            pass
    
    @database_sync_to_async
    def get_message(self, message_id):
        try:
            message = Message.objects.get(id=message_id)
            return {
                'id': message.id,
                'sender_id': message.sender.id,
                'content': message.content
            }
        except Message.DoesNotExist:
            return None
    
    @database_sync_to_async
    def get_group_members(self, group_id):
        from .models import GroupMember
        members = GroupMember.objects.filter(
            group_id=group_id, is_active=True
        ).values('user_id')
        return list(members)


class PresenceConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.user = self.scope["user"]
        if self.user.is_anonymous:
            await self.close()
            return
        
        self.presence_group_name = "presence"
        
        # Join presence group
        await self.channel_layer.group_add(
            self.presence_group_name,
            self.channel_name
        )
        
        await self.accept()
    
    async def disconnect(self, close_code):
        # Leave presence group
        await self.channel_layer.group_discard(
            self.presence_group_name,
            self.channel_name
        )
    
    async def user_joined(self, event):
        # Send user joined notification
        await self.send(text_data=json.dumps({
            'type': 'user_joined',
            'user': event['user']
        }))
    
    async def user_left(self, event):
        # Send user left notification
        await self.send(text_data=json.dumps({
            'type': 'user_left',
            'user': event['user']
        }))
    
    async def user_status_changed(self, event):
        # Send user status change notification
        await self.send(text_data=json.dumps({
            'type': 'user_status_changed',
            'user_id': event['user_id'],
            'status': event['status']
        }))
