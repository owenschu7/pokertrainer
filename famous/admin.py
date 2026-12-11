from django.contrib import admin

from .models import FamousHand, HandAction, HandPlayer


class HandPlayerInline(admin.TabularInline):
    model = HandPlayer
    extra = 2  # Shows 2 blank player rows by default


class HandActionInline(admin.TabularInline):
    model = HandAction
    extra = 5  # Shows 5 blank action rows by default
    ordering = ("step_order",)


@admin.register(FamousHand)
class FamousHandAdmin(admin.ModelAdmin):
    list_display = ("title", "event_name", "year", "small_blind", "big_blind")
    inlines = [HandPlayerInline, HandActionInline]
