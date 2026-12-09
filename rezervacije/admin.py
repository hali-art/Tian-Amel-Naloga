from django.contrib import admin

from .models import Storitev, Frizer, Rezervacija


@admin.register(Storitev)
class StoritevAdmin(admin.ModelAdmin):
    list_display = ('ime', 'cena', 'trajanje')
    search_fields = ('ime',)


@admin.register(Frizer)
class FrizerAdmin(admin.ModelAdmin):
    list_display = ('ime', 'uporabnik', 'zacetek_dela', 'konec_dela')


@admin.register(Rezervacija)
class RezervacijaAdmin(admin.ModelAdmin):
    list_display = ('datum', 'ura', 'frizer', 'storitev', 'uporabnik', 'status')
    list_filter = ('status', 'frizer', 'datum')
    search_fields = ('uporabnik__username', 'uporabnik__last_name')
    date_hierarchy = 'datum'
