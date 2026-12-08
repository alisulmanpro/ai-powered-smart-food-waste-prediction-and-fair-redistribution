from django.contrib import admin
from .models import UserProfile, DonorProfile

admin.site.register(UserProfile)
admin.site.register(DonorProfile)
