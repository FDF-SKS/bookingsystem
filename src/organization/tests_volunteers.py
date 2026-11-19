"""Tests for the contact book (volunteer list)."""
from django.test import TestCase
from django.urls import reverse

from .models import Team, TeamMembership, Volunteer


class VolunteerListTests(TestCase):
    def setUp(self):
        self.reader = Volunteer.objects.create_user(
            username='reader',
            email='reader@example.com',
            password='pw-12345-xyz',
        )
        self.client.force_login(self.reader)
        self.team = Team.objects.create(name='Sjak', short_name='SJ')
        self.volunteer = Volunteer.objects.create_user(
            username='aksel',
            email='aksel@example.com',
            password='pw-12345-xyz',
            first_name='Aksel',
            last_name='Munk-Hansen',
            phone='12 34 56 78',
        )
        TeamMembership.objects.create(team=self.team, member=self.volunteer)

    def test_contact_book_uses_list_layout_and_search(self):
        response = self.client.get(reverse('organization_Volunteer_list'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'id="volunteer-search"')
        self.assertContains(response, 'volunteer-row')
        self.assertContains(response, 'volunteer-row__inner')
        self.assertContains(response, 'volunteer-row__name')
        self.assertContains(response, 'volunteer-row__teams')
        self.assertContains(response, 'volunteer-row__contact')
        self.assertContains(response, 'volunteer-avatar')
        self.assertContains(response, 'volunteer-call')
        self.assertContains(response, 'href="tel:12345678"')
        self.assertContains(response, 'mailto:aksel@example.com')
        self.assertContains(response, 'Lav legeaftale')
        self.assertContains(
            response,
            f"{reverse('organization_VolunteerAppointment_create')}"
            f"?recipient=person:{self.volunteer.pk}",
        )
        # A volunteer cannot create an appointment with themselves.
        self.assertEqual(response.content.count(b'Lav legeaftale'), 1)
        self.assertContains(response, 'data-search="Aksel Munk-Hansen')
        self.assertContains(response, 'Sjak')
        self.assertContains(response, '12 34 56 78')
        # The old data-table integration (and its second search box) is gone.
        self.assertNotContains(response, 'simple-datatables')

    def test_inactive_volunteers_are_hidden(self):
        Volunteer.objects.filter(pk=self.volunteer.pk).update(is_active=False)

        response = self.client.get(reverse('organization_Volunteer_list'))

        self.assertNotContains(response, 'Munk-Hansen')
