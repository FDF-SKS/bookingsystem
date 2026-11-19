"""The per-user list of pages the service worker keeps available offline.

Only URLs the user can already open are included. Booking details are scoped
to the user's teams; staff do not pull in every booking in the system. Wiki
attachments are deliberately not listed (the service worker only caches images
from these pages).
"""
from __future__ import annotations

from constance import config
from django.db.models import Q
from django.urls import NoReverseMatch, reverse
from django.utils import timezone

MAX_OFFLINE_URLS = 500


def build_offline_manifest(user) -> list[str]:
    urls: list[str] = []
    seen: set[str] = set()

    def enabled(name: str) -> bool:
        return bool(getattr(config, name, True))

    def add(url: str | None) -> None:
        if url and url not in seen and len(urls) < MAX_OFFLINE_URLS:
            seen.add(url)
            urls.append(url)

    def add_name(name: str, *args, query: str | None = None) -> None:
        try:
            url = reverse(name, args=args)
        except NoReverseMatch:
            return
        if query:
            url = f'{url}?{query}'
        add(url)

    from organization.models import (
        Event,
        TeamEventMembership,
        TeamMembership,
        VolunteerAppointment,
    )

    team_ids = set(
        TeamMembership.objects.filter(member=user).values_list('team_id', flat=True)
    )

    # Core pages.
    add_name('index')
    add_name('Wiki_WikiPage_list')
    add_name('organization_Program_event_list')
    if enabled('APP_ENABLE_CONTACTS'):
        add_name('organization_Volunteer_list')

    # Booking lists, including the user's own and the shared team views.
    booking_lists = (
        ('APP_ENABLE_SJAK', 'Sjak_SjakBooking_list'),
        ('APP_ENABLE_TEKNIK', 'Teknik_TeknikBooking_list'),
        ('APP_ENABLE_AKTIVITETSTEAM', 'AktivitetsTeam_AktivitetsTeamBooking_mine'),
        ('APP_ENABLE_AKTIVITETSTEAM', 'AktivitetsTeam_AktivitetsTeamBooking_list'),
        ('APP_ENABLE_FOTO', 'Foto_FotoBooking_list'),
        ('APP_ENABLE_SOS', 'SOS_SOSBooking_list'),
        ('APP_ENABLE_DEPOT', 'Depot_DepotBooking_list'),
        ('APP_ENABLE_BUTIKKEN', 'Butikken_ButikkenOrder_list'),
        ('APP_ENABLE_BUTIKKEN', 'Butikken_TeamMealPlan_list'),
        ('APP_ENABLE_LEGEAFTALER', 'organization_VolunteerAppointment_list'),
    )
    for toggle, name in booking_lists:
        if enabled(toggle):
            add_name(name)

    # Item catalogues.
    item_lists = (
        ('APP_ENABLE_SJAK', 'Sjak_SjakItem_list'),
        ('APP_ENABLE_TEKNIK', 'Teknik_TeknikItem_list'),
        ('APP_ENABLE_AKTIVITETSTEAM', 'AktivitetsTeam_AktivitetsTeamItem_list'),
        ('APP_ENABLE_FOTO', 'Foto_FotoItem_list'),
        ('APP_ENABLE_SOS', 'SOS_SOSItem_list'),
        ('APP_ENABLE_DEPOT', 'Depot_DepotItem_list'),
        ('APP_ENABLE_BUTIKKEN', 'Butikken_ButikkenItem_list'),
    )
    for toggle, name in item_lists:
        if enabled(toggle):
            add_name(name)

    # Booking details for the user's teams.
    from AktivitetsTeam.models import AktivitetsTeamBooking
    from Butikken.models import ButikkenOrder, TeamMealPlan
    from Depot.models import DepotBooking
    from Foto.models import FotoBooking
    from Sjak.models import SjakBooking
    from SOS.models import SOSBooking
    from Teknik.models import TeknikBooking

    booking_details = (
        ('APP_ENABLE_SJAK', SjakBooking, 'Sjak_SjakBooking_detail'),
        ('APP_ENABLE_TEKNIK', TeknikBooking, 'Teknik_TeknikBooking_detail'),
        (
            'APP_ENABLE_AKTIVITETSTEAM',
            AktivitetsTeamBooking,
            'AktivitetsTeam_AktivitetsTeamBooking_detail',
        ),
        ('APP_ENABLE_FOTO', FotoBooking, 'Foto_FotoBooking_detail'),
        ('APP_ENABLE_SOS', SOSBooking, 'SOS_SOSBooking_detail'),
        ('APP_ENABLE_DEPOT', DepotBooking, 'Depot_DepotBooking_detail'),
        ('APP_ENABLE_BUTIKKEN', ButikkenOrder, 'Butikken_ButikkenOrder_detail'),
        ('APP_ENABLE_BUTIKKEN', TeamMealPlan, 'Butikken_TeamMealPlan_detail'),
    )
    for toggle, model, url_name in booking_details:
        if not enabled(toggle):
            continue
        for pk in model.objects.filter(team_id__in=team_ids).values_list(
            'pk', flat=True
        ):
            add_name(url_name, pk)

    # Appointments are already scoped by the model's visibility queryset.
    if enabled('APP_ENABLE_LEGEAFTALER'):
        for pk in VolunteerAppointment.objects.visible_to(user).values_list(
            'pk', flat=True
        ):
            add_name('organization_VolunteerAppointment_detail', pk)

    # Item details.
    from AktivitetsTeam.models import AktivitetsTeamItem
    from Butikken.models import ButikkenItem
    from Depot.models import DepotItem
    from Foto.models import FotoItem
    from Sjak.models import SjakItem
    from SOS.models import SOSItem
    from Teknik.models import TeknikItem

    item_details = (
        ('APP_ENABLE_SJAK', SjakItem.objects.all(), 'Sjak_SjakItem_detail'),
        ('APP_ENABLE_TEKNIK', TeknikItem.objects.all(), 'Teknik_TeknikItem_detail'),
        (
            'APP_ENABLE_AKTIVITETSTEAM',
            AktivitetsTeamItem.objects.filter(is_active=True),
            'AktivitetsTeam_AktivitetsTeamItem_detail',
        ),
        ('APP_ENABLE_FOTO', FotoItem.objects.all(), 'Foto_FotoItem_detail'),
        ('APP_ENABLE_SOS', SOSItem.objects.all(), 'SOS_SOSItem_detail'),
        ('APP_ENABLE_DEPOT', DepotItem.objects.all(), 'Depot_DepotItem_detail'),
        (
            'APP_ENABLE_BUTIKKEN',
            ButikkenItem.objects.filter(status=ButikkenItem.STATUS_ACTIVE),
            'Butikken_ButikkenItem_detail',
        ),
    )
    for toggle, queryset, url_name in item_details:
        if not enabled(toggle):
            continue
        for pk in queryset.values_list('pk', flat=True):
            add_name(url_name, pk)

    # Wiki articles (files are not prefetched).
    from Wiki.models import WikiPage

    for slug in WikiPage.objects.values_list('slug', flat=True):
        add_name('Wiki_WikiPage_detail', slug)

    # Programme pages: the shared framework for upcoming events and the user's
    # own team view where one exists.
    today = timezone.localdate()
    team_event_ids = TeamEventMembership.objects.filter(
        team_id__in=team_ids
    ).values_list('event_id', flat=True)
    events = (
        Event.objects.filter(end_date__gte=today)
        .filter(Q(is_active=True) | Q(pk__in=team_event_ids))
        .distinct()
    )
    for event in events.only('pk'):
        add_name('organization_Event_program', event.pk)
        for team_id in team_ids:
            add_name(
                'organization_Event_program',
                event.pk,
                query=f'team={team_id}',
            )

    return urls
