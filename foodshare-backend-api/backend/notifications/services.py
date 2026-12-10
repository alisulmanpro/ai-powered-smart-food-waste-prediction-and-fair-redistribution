from .models import Notification
def notify(user, event, title, message, data=None):
    return Notification.objects.create(recipient=user, event=event, title=title, message=message, data=data or {})
