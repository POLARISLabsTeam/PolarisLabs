import json
from io import StringIO
from django.test import TestCase
from django.core.management import call_command
from django.contrib.auth.hashers import check_password, make_password
from django.db import connection
from .models import AppUser, WasteEntry, Bin, CollectionRequest, Task, AuditLog

class SQLiteStartupTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command('seed_biotrack', stdout=StringIO())
    def test_sqlite_and_seed_counts(self):
        self.assertEqual(connection.vendor, 'sqlite')
        self.assertEqual([m.objects.count() for m in (AppUser,WasteEntry,Bin,CollectionRequest,Task,AuditLog)], [3,5,6,4,4,3])
    def test_home_and_health(self):
        self.assertContains(self.client.get('/'), 'BioTrack')
        response=self.client.get('/api/health')
        self.assertTrue(response.json()['ok'])
        self.assertEqual(response.json()['database'],'sqlite')
    def test_all_demo_logins(self):
        for username,password,role in [('admin','admin123','supervisor'),('staff','staff123','hospital'),('sanitation','staff123','sanitation')]:
            response=self.client.post('/api/login', data=json.dumps({'username':username,'password':password,'role':role}),content_type='application/json')
            self.assertEqual(response.status_code,200)
            self.assertEqual(response.json()['user']['role'],role)
    def test_invalid_password_and_role(self):
        for data,code in [({'username':'admin','password':'wrong'},401),({'username':'admin','password':'admin123','role':'hospital'},403)]:
            response=self.client.post('/api/login',data=json.dumps(data),content_type='application/json')
            self.assertEqual(response.status_code,code)
    def test_state_and_summary(self):
        self.assertEqual(len(self.client.get('/api/state').json()['waste']),5)
        self.assertEqual(self.client.get('/api/summary').json()['totalWasteToday'],80)
    def test_seed_does_not_reset_data_or_passwords(self):
        waste=WasteEntry.objects.get(pk='W-1001');waste.notes='Keep this note';waste.save()
        user=AppUser.objects.get(username='admin');user.password_hash=make_password('ChangedTestPassword');user.save()
        call_command('seed_biotrack',stdout=StringIO())
        self.assertEqual(WasteEntry.objects.get(pk='W-1001').notes,'Keep this note')
        self.assertTrue(check_password('ChangedTestPassword',AppUser.objects.get(username='admin').password_hash))
        self.assertEqual(WasteEntry.objects.count(),5)
    def test_sync_persists_in_sqlite(self):
        records=self.client.get('/api/state').json()['waste']
        records[0]['notes']='Persistence test'
        response=self.client.post('/api/sync',data=json.dumps({'waste':records}),content_type='application/json')
        self.assertEqual(response.status_code,200)
        self.assertEqual(WasteEntry.objects.get(pk=records[0]['id']).notes,'Persistence test')

    def test_login_without_role_selects_account_role(self):
        for username,password,role in [('admin','admin123','supervisor'),('staff','staff123','hospital'),('sanitation','staff123','sanitation')]:
            response=self.client.post('/api/login',data=json.dumps({'username':username,'password':password}),content_type='application/json')
            self.assertEqual(response.status_code,200)
            self.assertEqual(response.json()['user']['role'],role)
    def test_login_page_has_no_role_selector(self):
        response=self.client.get('/')
        self.assertNotContains(response,'id="role"')
        self.assertContains(response,'workspace opens automatically')
    def test_username_surrounding_spaces(self):
        response=self.client.post('/api/login',data=json.dumps({'username':' staff ','password':'staff123'}),content_type='application/json')
        self.assertEqual(response.status_code,200)
        self.assertEqual(response.json()['user']['role'],'hospital')
