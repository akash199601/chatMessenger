from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.utils import timezone
from chatapp.models import Group, GroupMember, Message
from authentication.models import OTP
import random

User = get_user_model()

class Command(BaseCommand):
    help = 'Create sample data for testing'

    def handle(self, *args, **options):
        self.stdout.write('Creating sample data...')
        
        # Create sample users
        users_data = [
            {
                'username': 'john_doe',
                'email': 'john@company.com',
                'first_name': 'John',
                'last_name': 'Doe',
                'mobile_number': '9876543210',
                'role': 'employee',
                'department': 'it'
            },
            {
                'username': 'jane_smith',
                'email': 'jane@company.com',
                'first_name': 'Jane',
                'last_name': 'Smith',
                'mobile_number': '9876543211',
                'role': 'employee',
                'department': 'hr'
            },
            {
                'username': 'bob_wilson',
                'email': 'bob@company.com',
                'first_name': 'Bob',
                'last_name': 'Wilson',
                'mobile_number': '9876543212',
                'role': 'group_admin',
                'department': 'finance'
            },
            {
                'username': 'alice_brown',
                'email': 'alice@company.com',
                'first_name': 'Alice',
                'last_name': 'Brown',
                'mobile_number': '9876543213',
                'role': 'employee',
                'department': 'marketing'
            },
            {
                'username': 'charlie_davis',
                'email': 'charlie@company.com',
                'first_name': 'Charlie',
                'last_name': 'Davis',
                'mobile_number': '9876543214',
                'role': 'employee',
                'department': 'operations'
            }
        ]
        
        created_users = []
        for user_data in users_data:
            user, created = User.objects.get_or_create(
                mobile_number=user_data['mobile_number'],
                defaults=user_data
            )
            if created:
                user.set_password('password123')
                user.is_mobile_verified = True
                user.save()
                created_users.append(user)
                self.stdout.write(f'Created user: {user.full_name}')
            else:
                created_users.append(user)
        
        # Create sample groups
        groups_data = [
            {
                'name': 'Development Team',
                'description': 'All developers and IT staff',
                'created_by': created_users[0]
            },
            {
                'name': 'Management',
                'description': 'Company management team',
                'created_by': created_users[2]
            },
            {
                'name': 'General Chat',
                'description': 'Company-wide announcements',
                'created_by': created_users[1]
            }
        ]
        
        created_groups = []
        for group_data in groups_data:
            group, created = Group.objects.get_or_create(
                name=group_data['name'],
                defaults=group_data
            )
            if created:
                created_groups.append(group)
                self.stdout.write(f'Created group: {group.name}')
            else:
                created_groups.append(group)
        
        # Add users to groups
        # Development Team - John, Bob, Alice
        for user in [created_users[0], created_users[2], created_users[3]]:
            GroupMember.objects.get_or_create(
                group=created_groups[0],
                user=user,
                defaults={'role': 'member' if user != created_users[2] else 'admin'}
            )
        
        # Management - Bob, Jane
        for user in [created_users[2], created_users[1]]:
            GroupMember.objects.get_or_create(
                group=created_groups[1],
                user=user,
                defaults={'role': 'member'}
            )
        
        # General Chat - All users
        for user in created_users:
            GroupMember.objects.get_or_create(
                group=created_groups[2],
                user=user,
                defaults={'role': 'member'}
            )
        
        # Create sample messages
        sample_messages = [
            # Private messages
            {
                'sender': created_users[0],
                'receiver': created_users[1],
                'content': 'Hi Jane, how are you doing today?'
            },
            {
                'sender': created_users[1],
                'receiver': created_users[0],
                'content': 'Hi John! I\'m doing great, thanks for asking!'
            },
            {
                'sender': created_users[2],
                'receiver': created_users[0],
                'content': 'John, can you review the finance report?'
            },
            {
                'sender': created_users[0],
                'receiver': created_users[2],
                'content': 'Sure Bob, I\'ll take a look at it right away.'
            },
            # Group messages
            {
                'sender': created_users[0],
                'group': created_groups[0],
                'content': 'Team, let\'s discuss the new project requirements.'
            },
            {
                'sender': created_users[3],
                'group': created_groups[0],
                'content': 'I\'ve prepared the documentation. Please check it out.'
            },
            {
                'sender': created_users[2],
                'group': created_groups[1],
                'content': 'Monthly meeting scheduled for next Monday.'
            },
            {
                'sender': created_users[1],
                'group': created_groups[2],
                'content': 'Welcome everyone to our company chat! 🎉'
            },
            {
                'sender': created_users[4],
                'group': created_groups[2],
                'content': 'Great initiative! This will help us communicate better.'
            }
        ]
        
        for msg_data in sample_messages:
            message = Message.objects.create(**msg_data)
            self.stdout.write(f'Created message: {message.content[:30]}...')
        
        self.stdout.write(self.style.SUCCESS('Sample data created successfully!'))
        self.stdout.write('\nLogin credentials:')
        self.stdout.write('Admin: 7007074912 / (your password)')
        self.stdout.write('John Doe: 9876543210 / password123')
        self.stdout.write('Jane Smith: 9876543211 / password123')
        self.stdout.write('Bob Wilson: 9876543212 / password123')
        self.stdout.write('Alice Brown: 9876543213 / password123')
        self.stdout.write('Charlie Davis: 9876543214 / password123')
