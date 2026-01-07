# Company Chat Messenger

A WhatsApp-like internal communication platform built with Django, designed for secure company messaging.

## Features

### Core Features
- **Real-time Messaging**: Instant chat with WebSocket support
- **Private & Group Chats**: One-to-one and group conversations
- **File Sharing**: Upload and share documents, images, PDFs, Excel files
- **Mobile OTP Authentication**: Secure login with mobile number + OTP
- **Online Status**: Real-time user presence indicators
- **Message Status**: Sent, delivered, read receipts
- **Search Functionality**: Find users and messages quickly

### Admin Dashboard
- **User Management**: Add/remove users, manage roles
- **Group Management**: Create and manage chat groups
- **Message Logs**: View all chat conversations (read-only)
- **File Logs**: Track shared files and downloads
- **Security Logs**: Monitor login attempts and security events
- **System Statistics**: Dashboard with usage analytics

### Security Features
- **Role-based Access Control**: Super Admin, Group Admin, Employee roles
- **File Type Validation**: Only allowed file types (PDF, Excel, DOCX, Images)
- **File Size Limits**: Configurable maximum file sizes
- **Login Tracking**: Detailed audit logs
- **OTP Security**: Time-based one-time passwords

## Technology Stack

- **Backend**: Django 4.2.7, Django REST Framework
- **Real-time**: Django Channels + WebSockets
- **Database**: SQLite (easily upgradable to PostgreSQL)
- **Cache/Message Broker**: Redis
- **Frontend**: Bootstrap 5, JavaScript, HTML5
- **Authentication**: JWT + Mobile OTP

## Installation

### Prerequisites
- Python 3.8+
- Redis server (for WebSocket support)

### Quick Setup

1. **Clone/Download the project**
   ```bash
   cd chatMessenger
   ```

2. **Create and activate virtual environment**
   ```bash
   python -m venv venv
   # On Windows:
   venv\Scripts\activate
   # On Linux/Mac:
   source venv/bin/activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Set up environment variables**
   ```bash
   # Copy .env file and update as needed
   cp .env.example .env
   ```

5. **Run database migrations**
   ```bash
   python manage.py makemigrations
   python manage.py migrate
   ```

6. **Create superuser**
   ```bash
   python manage.py createsuperuser
   ```

7. **Create sample data (optional)**
   ```bash
   python manage.py create_sample_data
   ```

8. **Start Redis server** (required for WebSockets)
   ```bash
   # On Windows with Redis installed
   redis-server
   
   # Or using Docker
   docker run -d -p 6379:6379 redis
   ```

9. **Run the development server**
   ```bash
   python manage.py runserver
   ```
   
   Or use the convenience script:
   ```bash
   python run_server.py
   ```

10. **Access the application**
   - Main Chat: http://localhost:8000
   - Admin Dashboard: http://localhost:8000/admin-dashboard/
   - Django Admin: http://localhost:8000/admin/

## Default Login Credentials

After running `create_sample_data`, you can use these credentials:

### Admin User
- **Mobile**: 7007074912
- **Password**: (Your superuser password)

### Sample Users
- **John Doe**: 9876543210 / password123
- **Jane Smith**: 9876543211 / password123
- **Bob Wilson**: 9876543212 / password123
- **Alice Brown**: 9876543213 / password123
- **Charlie Davis**: 9876543214 / password123

## Project Structure

```
chatMessenger/
├── chatmessenger/          # Main Django project
│   ├── settings.py        # Project settings
│   ├── urls.py           # Main URL configuration
│   ├── asgi.py           # ASGI config for WebSockets
│   └── wsgi.py           # WSGI config
├── authentication/        # User authentication app
│   ├── models.py         # User, OTP, LoginLog models
│   ├── views.py          # Login, OTP, profile views
│   ├── serializers.py    # DRF serializers
│   └── backends.py       # Custom authentication
├── chatapp/              # Core chat functionality
│   ├── models.py         # Message, Group, ChatFile models
│   ├── views.py          # Chat API views
│   ├── consumers.py      # WebSocket consumers
│   ├── serializers.py    # Chat serializers
│   └── routing.py        # WebSocket routing
├── admin_dashboard/      # Admin panel
│   ├── models.py         # System stats, logs
│   ├── views.py          # Admin dashboard views
│   └── urls.py           # Admin URLs
├── templates/            # HTML templates
│   ├── authentication/   # Login templates
│   ├── chatapp/          # Chat interface
│   └── admin_dashboard/  # Admin panel templates
├── static/               # CSS, JS, images
│   ├── css/             # Stylesheets
│   ├── js/              # JavaScript files
│   └── images/          # Static images
├── media/               # User uploads (files, profile pics)
├── requirements.txt     # Python dependencies
├── .env                # Environment variables
└── README.md           # This file
```

## Configuration

### Environment Variables
Edit `.env` file to configure:

```env
SECRET_KEY=your-secret-key-here
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1
```

### Database Configuration
For production, update `settings.py`:

```python
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': 'chatmessenger',
        'USER': 'postgres',
        'PASSWORD': 'password',
        'HOST': 'localhost',
        'PORT': '5432',
    }
}
```

### Redis Configuration
Ensure Redis is running for WebSocket functionality. Update in `settings.py`:

```python
CHANNEL_LAYERS = {
    'default': {
        'BACKEND': 'channels_redis.core.RedisChannelLayer',
        'CONFIG': {
            "hosts": [('127.0.0.1', 6379)],
        },
    },
}
```

## Usage

### For Employees
1. Open the application URL
2. Login with mobile number and password
3. Or use OTP login option
4. Start chatting with colleagues
5. Create groups for team discussions
6. Share files and documents

### For Admins
1. Access admin dashboard at `/admin-dashboard/`
2. Manage users and groups
3. Monitor system activity
4. View security logs
5. Configure system settings

## API Endpoints

### Authentication
- `POST /auth/api/login/` - Login with password
- `POST /auth/api/send-otp/` - Send OTP
- `POST /auth/api/verify-otp/` - Verify OTP
- `GET /auth/api/profile/` - Get user profile

### Chat
- `GET /chat/api/chats/` - Get chat list
- `GET /chat/api/messages/` - Get messages
- `POST /chat/api/send-message/` - Send message
- `POST /chat/api/upload-file/` - Upload file
- `GET /chat/api/users/` - Get user list
- `POST /chat/api/groups/create/` - Create group

### WebSocket
- `ws://localhost:8000/ws/chat/` - Real-time chat
- `ws://localhost:8000/ws/presence/` - User presence

## Security Considerations

1. **Change default passwords** before deployment
2. **Use HTTPS** in production
3. **Configure proper CORS** settings
4. **Set up Redis authentication**
5. **Regular security updates**
6. **Backup database regularly**
7. **Monitor security logs**

## Production Deployment

### Using Docker
```dockerfile
# Dockerfile example
FROM python:3.9
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
EXPOSE 8000
CMD ["daphne", "-b", "0.0.0.0", "-p", "8000", "chatmessenger.asgi:application"]
```

### Using Gunicorn + Nginx
```bash
# Install Gunicorn
pip install gunicorn

# Run with Daphne (for WebSockets)
daphne chatmessenger.asgi:application -b 0.0.0.0 -p 8000
```

## Troubleshooting

### Common Issues

1. **WebSocket not working**
   - Ensure Redis is running
   - Check ASGI configuration
   - Verify WebSocket URL

2. **File upload not working**
   - Check media folder permissions
   - Verify file size limits
   - Check allowed file types

3. **OTP not sending**
   - Check mobile number format
   - Verify SMTP settings for email OTP
   - Check OTP expiry time

4. **Database errors**
   - Run migrations: `python manage.py migrate`
   - Check database connection
   - Verify database permissions

## Support

For issues and questions:
1. Check the troubleshooting section
2. Review Django and Channels documentation
3. Check system logs for errors
4. Verify Redis connection status

## License

This project is for internal company use only.
