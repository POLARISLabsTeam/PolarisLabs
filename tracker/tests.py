from datetime import timedelta
from decimal import Decimal
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone
from .models import Activity, Bin, CollectionRequest, Department, DisposalRecord, Hospital, Issue, User, WasteCategory, WasteEntry
from .services import add_waste, change_task, request_collection

class WorkflowTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.h1 = Hospital.objects.create(name='Hospital A',address='A road')
        cls.h2 = Hospital.objects.create(name='Hospital B',address='B road')
        cls.d1 = Department.objects.create(hospital=cls.h1,name='Emergency')
        cls.d2 = Department.objects.create(hospital=cls.h2,name='Pathology')
        cls.d3 = Department.objects.create(hospital=cls.h1,name='Pathology')
        cls.admin = User.objects.create_user('admin',password='StrongPassword!12',role='admin')
        cls.hospital = User.objects.create_user('hospital',password='StrongPassword!12',role='hospital',hospital=cls.h1,department=cls.d1)
        cls.other = User.objects.create_user('other',password='StrongPassword!12',role='hospital',hospital=cls.h2,department=cls.d2)
        cls.same_hospital = User.objects.create_user('same',password='StrongPassword!12',role='hospital',hospital=cls.h1,department=cls.d3)
        cls.worker = User.objects.create_user('worker',password='StrongPassword!12',role='sanitation')
        cls.worker2 = User.objects.create_user('worker2',password='StrongPassword!12',role='sanitation')
        cls.categories = [WasteCategory.objects.create(code=code) for code in WasteCategory.Code.values]
        cls.bin = Bin.objects.create(code='A-Y-01',department=cls.d1,category=cls.categories[0],capacity_kg=10)
        cls.other_bin = Bin.objects.create(code='B-R-01',department=cls.d2,category=cls.categories[1],capacity_kg=20)
    def setUp(self): cache.clear()
    def entry(self, user=None, bin=None):
        return add_waste(user or self.hospital,{'bin':bin or self.bin,'weight_kg':Decimal('2.50'),'notes':'Test entry'})
    def task(self):
        entry=self.entry()
        return request_collection(self.hospital,{'entry':entry,'due_at':timezone.now()+timedelta(hours=2),'special':False,'instructions':''})
    def assign(self, task): return change_task(self.admin,task.pk,'assign',{'assigned_to':self.worker})
    def test_complete_flow_via_http(self):
        self.client.force_login(self.hospital)
        self.assertEqual(self.client.post(reverse('add_entry'),{'bin':self.bin.pk,'weight_kg':'2.50','notes':'Ward waste'}).status_code,302)
        entry=WasteEntry.objects.get()
        self.assertEqual(self.client.post(reverse('new_request'),{'entry':entry.pk,'due_at':(timezone.localtime()+timedelta(hours=2)).strftime('%Y-%m-%dT%H:%M'),'special':'on','instructions':'Priority ward pickup'}).status_code,302)
        task=CollectionRequest.objects.get()
        self.client.force_login(self.admin)
        self.assertEqual(self.client.post(reverse('task',args=[task.pk]),{'action':'assign','assigned_to':self.worker.pk}).status_code,302)
        self.client.force_login(self.worker)
        self.assertEqual(self.client.post(reverse('task',args=[task.pk]),{'action':'start'}).status_code,302)
        self.assertEqual(self.client.post(reverse('task',args=[task.pk]),{'action':'collect','bin_code':self.bin.code}).status_code,302)
        self.assertEqual(self.bin.load_kg,0)
        self.client.force_login(self.admin)
        self.assertEqual(self.client.post(reverse('task',args=[task.pk]),{'action':'dispose','facility':'Demo facility','method':'Treatment','reference':'CERT-01'}).status_code,302)
        task.refresh_from_db()
        self.assertEqual(task.status,'disposed')
        self.assertEqual(DisposalRecord.objects.count(),1)
        self.assertEqual(Activity.objects.count(),6)
        response=self.client.get(reverse('reports'),{'period':'daily','date':timezone.localdate().isoformat()})
        self.assertEqual(response.context['totals'],{'generated':Decimal('2.50'),'collected':Decimal('2.50'),'disposed':Decimal('2.50')})
        dashboard=self.client.get(reverse('dashboard',args=['admin']))
        self.assertEqual(dashboard.context['pending'],0)
    def test_hospital_isolation(self):
        task=self.task()
        for user in [self.other,self.same_hospital,self.worker2]:
            self.client.force_login(user)
            self.assertEqual(self.client.get(reverse('task',args=[task.pk])).status_code,404)
            self.assertNotContains(self.client.get(reverse('entries')),'A-Y-01')
    def test_cannot_forge_entry_bin(self):
        self.client.force_login(self.hospital)
        response=self.client.post(reverse('add_entry'),{'bin':self.other_bin.pk,'weight_kg':'2','notes':''})
        self.assertEqual(response.status_code,200)
        self.assertEqual(WasteEntry.objects.count(),0)
    def test_cannot_request_other_entry(self):
        entry=self.entry(self.other,self.other_bin)
        self.client.force_login(self.hospital)
        response=self.client.post(reverse('new_request'),{'entry':entry.pk,'due_at':(timezone.localtime()+timedelta(hours=2)).strftime('%Y-%m-%dT%H:%M')})
        self.assertEqual(response.status_code,200)
        self.assertEqual(CollectionRequest.objects.count(),0)
    def test_role_restricted_routes(self):
        for user in [self.hospital,self.worker]:
            self.client.force_login(user)
            for url in [reverse('directory',args=['staff']),reverse('directory',args=['hospitals']),reverse('dashboard',args=['admin'])]:
                self.assertEqual(self.client.get(url).status_code,403)
        self.client.force_login(self.worker)
        self.assertEqual(self.client.get(reverse('reports')).status_code,403)
        self.assertEqual(self.client.get(reverse('add_entry')).status_code,403)
    def test_dashboard_role_routing(self):
        for user in [self.admin,self.hospital,self.worker]:
            self.client.force_login(user)
            self.assertRedirects(self.client.get('/'),reverse('dashboard',args=[user.role]))
    def test_login_and_logout(self):
        response=self.client.post('/login/',{'username':'hospital','password':'StrongPassword!12'})
        self.assertRedirects(response,'/',fetch_redirect_response=False)
        self.assertEqual(self.client.get('/logout/').status_code,405)
        self.assertRedirects(self.client.post('/logout/'),'/login/')
    def test_csrf_required(self):
        client=Client(enforce_csrf_checks=True)
        client.force_login(self.hospital)
        self.assertEqual(client.post(reverse('add_entry'),{'bin':self.bin.pk,'weight_kg':2}).status_code,403)
    def test_login_throttle(self):
        for _ in range(8): self.client.post('/login/',{'username':'hospital','password':'wrong'})
        response=self.client.post('/login/',{'username':'hospital','password':'StrongPassword!12'})
        self.assertContains(response,'Too many attempts')
    def test_bin_capacity_and_positive_weight(self):
        self.entry()
        for value in ['8','0','-1']:
            with self.assertRaises(ValidationError): add_waste(self.hospital,{'bin':self.bin,'weight_kg':Decimal(value),'notes':''})
        self.assertEqual(WasteEntry.objects.count(),1)
    def test_duplicate_request_rejected(self):
        task=self.task()
        with self.assertRaises(ValidationError): request_collection(self.hospital,{'entry':task.entry,'due_at':timezone.now(),'special':False,'instructions':''})
        self.assertEqual(CollectionRequest.objects.count(),1)
    def test_wrong_bin_rejected(self):
        task=self.assign(self.task())
        self.client.force_login(self.worker)
        response=self.client.post(reverse('task',args=[task.pk]),{'action':'collect','bin_code':'WRONG'})
        self.assertContains(response,'Bin code does not match')
        task.refresh_from_db()
        self.assertEqual(task.status,'assigned')
        self.assertEqual(self.bin.load_kg,Decimal('2.50'))
    def test_invalid_transitions_and_duplicate_collection(self):
        task=self.assign(self.task())
        with self.assertRaises(ValidationError): change_task(self.admin,task.pk,'dispose',{'facility':'A','method':'B','reference':'C'})
        change_task(self.worker,task.pk,'collect',{'bin_code':self.bin.code})
        with self.assertRaises(ValidationError): change_task(self.worker,task.pk,'collect',{'bin_code':self.bin.code})
        self.assertEqual(DisposalRecord.objects.count(),0)
    def test_hospital_cannot_assign(self):
        task=self.task()
        self.client.force_login(self.hospital)
        self.assertEqual(self.client.post(reverse('task',args=[task.pk]),{'action':'assign','assigned_to':self.worker.pk}).status_code,403)
    def test_unassigned_worker_cannot_mutate(self):
        task=self.assign(self.task())
        self.client.force_login(self.worker2)
        self.assertEqual(self.client.post(reverse('task',args=[task.pk]),{'action':'collect','bin_code':self.bin.code}).status_code,404)
    def test_issue_and_resolution(self):
        task=self.assign(self.task())
        self.client.force_login(self.worker)
        self.assertEqual(self.client.post(reverse('task',args=[task.pk]),{'action':'issue','description':'Access blocked'}).status_code,302)
        issue=Issue.objects.get()
        self.client.force_login(self.admin)
        self.assertEqual(self.client.post(reverse('resolve_issue',args=[issue.pk]),{'resolution':'Access restored'}).status_code,302)
        issue.refresh_from_db()
        self.assertIsNotNone(issue.resolved_at)
    def test_event_date_reports_and_monthly(self):
        task=self.assign(self.task())
        task.entry.created_at=timezone.now()-timedelta(days=40)
        task.entry.save()
        change_task(self.worker,task.pk,'collect',{'bin_code':self.bin.code})
        self.client.force_login(self.admin)
        for period in ['daily','monthly']:
            response=self.client.get(reverse('reports'),{'period':period,'date':timezone.localdate().isoformat()})
            self.assertEqual(response.context['totals']['generated'],0)
            self.assertEqual(response.context['totals']['collected'],Decimal('2.50'))
    def test_report_scope_and_csv(self):
        self.entry();self.entry(self.other,self.other_bin)
        self.client.force_login(self.hospital)
        args={'period':'daily','date':timezone.localdate().isoformat(),'format':'csv'}
        response=self.client.get(reverse('reports'),args)
        self.assertContains(response,'Hospital A')
        self.assertNotContains(response,'Hospital B')
        args['hospital']=self.h2.pk
        response=self.client.get(reverse('reports'),args)
        self.assertEqual(response.context['rows'],[])
    def test_csv_formula_escaping(self):
        self.h1.name='=DANGEROUS()';self.h1.save();self.entry()
        self.client.force_login(self.admin)
        response=self.client.get(reverse('reports'),{'period':'daily','date':timezone.localdate().isoformat(),'format':'csv'})
        self.assertContains(response,"'=DANGEROUS()")
    def test_qr_access_and_payload(self):
        self.client.force_login(self.hospital)
        self.assertEqual(self.client.get(reverse('bin_qr',args=[self.bin.pk]))['Content-Type'],'image/svg+xml')
        self.assertEqual(self.client.get(reverse('bin_qr',args=[self.other_bin.pk])).status_code,403)
    def test_special_collection_requires_instructions(self):
        entry=self.entry();self.client.force_login(self.hospital)
        response=self.client.post(reverse('new_request'),{'entry':entry.pk,'due_at':(timezone.localtime()+timedelta(hours=2)).strftime('%Y-%m-%dT%H:%M'),'special':'on'})
        self.assertContains(response,'Explain the special collection requirements')
        self.assertFalse(CollectionRequest.objects.exists())
    def test_staff_form_enforces_department(self):
        self.client.force_login(self.admin)
        response=self.client.post(reverse('directory',args=['staff']),{'username':'new','role':'hospital','hospital':self.h1.pk,'department':self.d2.pk,'password1':'StrongPassword!45','password2':'StrongPassword!45'})
        self.assertContains(response,'Department must belong')
        self.assertFalse(User.objects.filter(username='new').exists())
    def test_all_screens_render(self):
        task=self.assign(self.task())
        for user in [self.admin,self.hospital,self.worker]:
            self.client.force_login(user)
            urls=[reverse('dashboard',args=[user.role]),reverse('tasks'),reverse('entries'),reverse('task',args=[task.pk])]
            if user.role!='sanitation': urls += [reverse('reports'),reverse('inventory')]
            if user.role=='hospital': urls += [reverse('add_entry'),reverse('new_request')]
            if user.role!='hospital': urls += [reverse('issues')]
            if user.role=='admin': urls += [reverse('directory',args=[kind]) for kind in ['staff','hospitals','departments','bins']]
            for url in urls:
                with self.subTest(user=user.username,url=url): self.assertEqual(self.client.get(url).status_code,200)
    def test_unauthenticated_redirect(self):
        self.assertEqual(self.client.get(reverse('tasks')).status_code,302)
    def test_seed_idempotence(self):
        from django.core.management import call_command
        from django.core.management.base import CommandError
        with self.assertRaises(CommandError): call_command('seed_demo')

    def test_report_export_defaults(self):
        self.entry();self.client.force_login(self.admin)
        response=self.client.get(reverse('reports'),{'format':'csv'})
        self.assertEqual(response['Content-Type'],'text/csv')
        self.assertContains(response,'Hospital A')
    def test_invalid_report_date(self):
        self.client.force_login(self.admin)
        response=self.client.get(reverse('reports'),{'date':'not-a-date'})
        self.assertContains(response,'Enter a valid date')
    def test_duplicate_disposal_rejected(self):
        task=self.assign(self.task())
        change_task(self.worker,task.pk,'collect',{'bin_code':self.bin.code})
        data={'facility':'A','method':'B','reference':'C'}
        change_task(self.admin,task.pk,'dispose',data)
        with self.assertRaises(ValidationError): change_task(self.admin,task.pk,'dispose',data)
        self.assertEqual(DisposalRecord.objects.count(),1)


class SeedDemoTests(TestCase):
    def test_fresh_seed_is_repeatable_and_consistent(self):
        from io import StringIO
        from django.core.management import call_command
        out=StringIO()
        call_command('seed_demo',stdout=out)
        self.assertEqual(Hospital.objects.count(),3)
        self.assertEqual(Department.objects.count(),6)
        self.assertEqual(Bin.objects.count(),24)
        self.assertEqual(WasteCategory.objects.count(),4)
        self.assertEqual(WasteEntry.objects.count(),168)
        self.assertEqual(set(User.objects.values_list('role',flat=True)),{'admin','hospital','sanitation'})
        for bin in Bin.objects.all(): self.assertLessEqual(bin.load_kg,bin.capacity_kg)
        self.assertFalse(DisposalRecord.objects.filter(disposed_at__gt=timezone.now()).exists())
        counts=(WasteEntry.objects.count(),CollectionRequest.objects.count(),User.objects.count())
        call_command('seed_demo',stdout=out)
        self.assertEqual(counts,(WasteEntry.objects.count(),CollectionRequest.objects.count(),User.objects.count()))
        for username in ['supervisor','hospital','sanitation']:
            self.assertTrue(self.client.login(username=username,password='BioTrackDemo!2026'))
            self.assertEqual(self.client.get('/',follow=True).status_code,200)
