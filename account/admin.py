from django.contrib import admin

# Register your models here.

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User


@admin.register(User)

class CustomUserAdmin(UserAdmin):

    ordering = ("email",)

    list_display = ("email","first_name","last_name", "is_active","is_staff")

    fieldsets = (
    (None, {"fields":("email","password")}),
    ("Personal Info",{"fields":("first_name","last_name")}),
    ("Permissions",{
        "fields":(
            "is_active",
            "is_staff",
            "is_superuser",
            "groups",
            "user_permissions",

                              )}),

    ("Important dates",{"fields":("last_login","date_joined")}),
    )

    add_fieldsets = (
        (None, {
            "classes":("wide",),
            "fields":("email","password1","password2"),
        }),
    )